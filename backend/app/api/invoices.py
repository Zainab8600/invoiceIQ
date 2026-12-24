from uuid import uuid4, UUID

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    UploadFile,
    Query,
)
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_membership
from app.database import get_db
from app.models import Invoice, AuditLog, Membership
from app.services.storage import (
    get_s3_client,
    ensure_bucket,
    upload_file,
    delete_file,
)

router = APIRouter(prefix="/invoices", tags=["Invoices"])

MAX_FILE_SIZE = 10 * 1024 * 1024

ALLOWED_TYPES = {
    "application/pdf": (b"%PDF-", "pdf"),
    "image/jpeg": (b"\xff\xd8\xff", "jpg"),
    "image/png": (b"\x89PNG\r\n\x1a\n", "png"),
}


@router.post("/upload", status_code=201)
async def upload_invoice(
    file: UploadFile = File(...),
    membership: Membership = Depends(get_current_membership),
    db: AsyncSession = Depends(get_db),
):
    content = await file.read(MAX_FILE_SIZE + 1)

    if not content:
        raise HTTPException(400, "The uploaded file is empty")

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(413, "Maximum file size is 10 MB")

    detected_type = None

    for content_type, (signature, extension) in ALLOWED_TYPES.items():
        if content.startswith(signature):
            detected_type = (content_type, extension)
            break

    if detected_type is None:
        raise HTTPException(
            415,
            "Only PDF, JPEG and PNG files are supported",
        )

    content_type, extension = detected_type

    invoice_id = uuid4()
    file_key = (
        f"companies/{membership.company_id}/"
        f"invoices/{invoice_id}.{extension}"
    )

    client = get_s3_client()

    try:
        ensure_bucket(client)
        upload_file(client, file_key, content, content_type)
    except Exception:
        raise HTTPException(
            503,
            "Invoice storage is currently unavailable",
        )

    invoice = Invoice(
        id=invoice_id,
        company_id=membership.company_id,
        invoice_number=f"UPLOADED-{invoice_id.hex[:12].upper()}",
        source_file_key=file_key,
        status="uploaded",
    )

    audit = AuditLog(
        company_id=membership.company_id,
        user_id=membership.user_id,
        action="invoice_uploaded",
        entity_type="invoice",
        entity_id=str(invoice_id),
        details={"file_type": content_type, "file_size": len(content)},
    )

    try:
        db.add_all([invoice, audit])
        await db.commit()
    except Exception:
        await db.rollback()

        try:
            delete_file(client, file_key)
        except Exception:
            pass

        raise HTTPException(500, "Could not save invoice record")

    return {
        "message": "Invoice uploaded successfully",
        "invoice_id": str(invoice_id),
        "invoice_number": invoice.invoice_number,
        "status": invoice.status,
        "file_type": content_type,
    }


@router.get("/")
async def list_invoices(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    membership: Membership = Depends(get_current_membership),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Invoice)
        .where(Invoice.company_id == membership.company_id)
        .order_by(desc(Invoice.created_at))
        .offset(skip)
        .limit(limit)
    )

    invoices = result.scalars().all()

    return [
        {
            "id": str(invoice.id),
            "invoice_number": invoice.invoice_number,
            "status": invoice.status,
            "currency": invoice.currency,
            "total": invoice.total,
            "created_at": invoice.created_at,
        }
        for invoice in invoices
    ]


@router.get("/{invoice_id}")
async def get_invoice(
    invoice_id: UUID,
    membership: Membership = Depends(get_current_membership),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Invoice).where(
            Invoice.id == invoice_id,
            Invoice.company_id == membership.company_id,
        )
    )

    invoice = result.scalar_one_or_none()

    if not invoice:
        raise HTTPException(404, "Invoice not found")

    return {
        "id": str(invoice.id),
        "invoice_number": invoice.invoice_number,
        "status": invoice.status,
        "source_file_key": invoice.source_file_key,
        "invoice_date": invoice.invoice_date,
        "due_date": invoice.due_date,
        "subtotal": invoice.subtotal,
        "vat_total": invoice.vat_total,
        "total": invoice.total,
        "currency": invoice.currency,
    }