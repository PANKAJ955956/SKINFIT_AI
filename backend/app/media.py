from io import BytesIO
from pathlib import Path
from uuid import uuid4
from functools import lru_cache
from fastapi import HTTPException
from PIL import Image, ImageOps
from app.core.config import settings
from app.api.v1.users import granted
from app.models.assessment import ImageMetadata


async def upload(file, user, db):
    if not await granted(db, user.id, "processing"):
        raise HTTPException(403, "Enable image processing in Privacy first.")
    limit = settings.MAX_UPLOAD_SIZE_MB * 1048576
    data = await file.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(413, "File too large")
    try:
        with Image.open(BytesIO(data), formats=["JPEG", "PNG", "WEBP"]) as im:
            if (
                Image.MIME[im.format] != file.content_type
                or im.width * im.height > 12000000
                or getattr(im, "is_animated", False)
            ):
                raise ValueError()
            im.verify()
    except Exception:
        raise HTTPException(
            422, "Use a valid still JPEG, PNG or WebP under 12 megapixels"
        )
    return data


@lru_cache
def bucket():
    import boto3
    from botocore.config import Config

    if not settings.R2_ENDPOINT.startswith("https://") or not all(
        (settings.R2_BUCKET, settings.R2_ACCESS_KEY_ID, settings.R2_SECRET_ACCESS_KEY)
    ):
        raise HTTPException(503, "Private storage unavailable")
    return boto3.client(
        "s3",
        endpoint_url=settings.R2_ENDPOINT,
        region_name="auto",
        aws_access_key_id=settings.R2_ACCESS_KEY_ID,
        aws_secret_access_key=settings.R2_SECRET_ACCESS_KEY,
        config=Config(
            signature_version="s3v4",
            connect_timeout=4,
            read_timeout=8,
            retries={"max_attempts": 1},
        ),
    )


def save(uid, data):
    with Image.open(BytesIO(data)) as im:
        buf = BytesIO()
        ImageOps.exif_transpose(im).convert("RGB").save(buf, "JPEG", quality=92)
    key = f"{uid}/{uuid4().hex}.jpg"
    bucket().put_object(
        Bucket=settings.R2_BUCKET,
        Key=key,
        Body=buf.getvalue(),
        ContentType="image/jpeg",
        CacheControl="private,no-store",
    )
    return ImageMetadata(
        user_id=uid,
        filename=key.split("/")[-1],
        file_path="r2:" + key,
        file_size_bytes=buf.tell(),
        mime_type="image/jpeg",
        image_type="skin",
    )


def erase(img):
    if img.file_path.startswith("r2:" + img.user_id + "/"):
        bucket().delete_object(Bucket=settings.R2_BUCKET, Key=img.file_path[3:])
    else:
        p = Path(img.file_path).resolve()
        if (
            p.parent != Path(settings.IMAGE_STORAGE_PATH).resolve()
            or p.name != img.filename
        ):
            raise HTTPException(409, "Review legacy storage path")
        p.unlink(missing_ok=True)
