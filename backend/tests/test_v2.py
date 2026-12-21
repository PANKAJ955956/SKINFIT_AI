import pytest, io
from PIL import Image
from app.agents import copilot
from app.models import ImageMetadata, User
from app.core.config import settings
from sqlalchemy import select

pytestmark = pytest.mark.asyncio
root = "/api/v1"


async def login(client, name):
    data = dict(email=name + "@example.org", password="long password 123")
    assert (
        await client.post(
            root + "/auth/register", json=dict(**data, terms_consent=True)
        )
    ).status_code == 201
    token = (await client.post(root + "/auth/login", json=data)).json()["access_token"]
    return {"Authorization": "Bearer " + token}


@pytest.mark.parametrize(
    "q,route",
    [
        ("my report", "skin"),
        ("blur", "quality"),
        ("progress", "progress"),
        ("ingredients: ceramide", "ingredients"),
        ("routine", "routine"),
        ("recommend", "products"),
        ("diet", "wellness"),
        ("profile", "profile"),
        ("breathing difficulty", "safety"),
        ("सनस्क्रीन", "research"),
    ],
)
async def test_routes(q, route):
    state = await copilot.ainvoke(
        dict(query=q, evidence=True, external=False, context={})
    )
    assert state["route"] == route and state["answer"]
    if route in ("research", "routine", "safety"):
        assert state["citations"][0]["source"].startswith("https://")


async def test_permissions(client, db_session, monkeypatch, tmp_path):
    a = await login(client, "alice")
    b = await login(client, "bob")
    assert (await client.get(root + "/progress", headers=a)).json()[
        "current_streak_days"
    ] == 0
    assert (await client.post(root + "/rag/ingest", headers=a)).status_code == 403
    assert (await client.get("/storage/test.jpg")).status_code == 404
    files = {"file": ("a.jpg", b"abc", "image/jpeg")}
    path = root + "/skin/analyze"
    assert (await client.post(path, headers=a, files=files)).status_code == 403

    async def consent(value):
        assert (
            await client.post(
                root + "/users/consent",
                headers=a,
                json=dict(consent_type="processing:v2", is_granted=value),
            )
        ).status_code == 200

    await consent(True)
    assert (await client.post(path, headers=a, files=files)).status_code == 422
    buf = io.BytesIO()
    Image.new("RGB", (400, 400)).save(buf, "PNG")
    files = {"file": ("a.png", buf.getvalue(), "image/png")}
    assert (await client.post(path, headers=a, files=files)).status_code == 422
    await consent(False)
    assert (await client.post(path, headers=a, files=files)).status_code == 403
    msg = await client.post(
        root + "/assistant/chat", headers=a, json={"message": "sunscreen"}
    )
    cid = msg.json()["conversation_id"]
    assert (
        await client.post(
            root + "/assistant/chat",
            headers=b,
            json=dict(message="why", conversation_id=cid),
        )
    ).status_code == 404
    assert (
        await client.put(
            root + "/users/profile",
            headers=a,
            json=dict(
                self_reported_skin_type="dry",
                age=25,
                height_cm=172,
                weight_kg=65,
                dietary_preferences=["vegan"],
            ),
        )
    ).status_code == 200
    menu = await client.post(
        root + "/wellness/plan", headers=a, json={"screened": True}
    )
    assert len(menu.json()["days"]) == 7 and "paneer" not in menu.text
    assert (
        await client.post(root + "/wellness/plan", headers=a, json={})
    ).status_code == 422
    assert all(
        "vegan" in x["product"]["tags"]
        for x in (await client.post(root + "/recommendations", headers=a)).json()
    )
    await client.put(
        root + "/users/profile", headers=a, json=dict(dietary_preferences=[])
    )
    recs = (await client.post(root + "/recommendations", headers=a)).json()
    assert recs[0]["id"]
    assert (
        await client.post(
            root + "/recommendations/feedback",
            headers=b,
            json=dict(recommendation_id=recs[0]["id"]),
        )
    ).status_code == 404
    monkeypatch.setattr(settings, "IMAGE_STORAGE_PATH", str(tmp_path))
    photo = tmp_path / "test.jpg"
    photo.write_bytes(b"test")
    uid = await db_session.scalar(
        select(User.id).where(User.email == "alice@example.org")
    )
    db_session.add(
        ImageMetadata(
            user_id=uid,
            filename=photo.name,
            file_path=str(photo),
            file_size_bytes=4,
            mime_type="image/jpeg",
            image_type="skin",
        )
    )
    await db_session.commit()
    await client.delete(root + "/account/images", headers=b)
    assert photo.exists()
    await client.delete(root + "/account/images", headers=a)
    assert not photo.exists()
    assert (await client.delete(root + "/account", headers=a)).status_code == 200
    assert (await client.get(root + "/users/me", headers=a)).status_code == 404


async def test_label(client):
    r = await client.post(
        root + "/products/ingredients/check",
        json=dict(label="Aqua, Parfum, Ceramide NP", allergies=["fragrance"]),
    )
    assert r.json()[1]["matches"] == ["fragrance"] and r.json()[2]["source"]


async def test_no_source(client):
    r = await client.post(root + "/assistant/chat", json=dict(message="asteroid orbit"))
    assert "reviewed source" in r.json()["message"]["content"]


async def test_real_scan(client, db_session):
    from pathlib import Path

    if not (Path(settings.MODEL_DIR) / "face.task").exists():
        pytest.skip("Install face.task for this integration test")
    from matplotlib.cbook import get_sample_data

    h = await login(client, "fixture")
    await client.post(
        root + "/users/consent",
        headers=h,
        json=dict(consent_type="processing:v2", is_granted=True),
    )
    with get_sample_data("grace_hopper.jpg") as image:
        r = await client.post(
            root + "/skin/analyze",
            headers=h,
            files={"file": ("fixture.jpg", image.read(), "image/jpeg")},
        )
    assert r.status_code == 200, r.text[:150]
    report = r.json()
    assert report["image_id"] is None and report["confidence_score"] is None
    assert report["annotated_image_url"].startswith("data:image/jpeg")
    assert all(
        k in report["summary"]
        for k in ("chin", "nose", "forehead", "left cheek", "right cheek")
    )
    assert not await db_session.scalar(
        select(ImageMetadata.id).where(ImageMetadata.user_id == report["user_id"])
    )
    path = root + "/skin/assessments/" + report["id"]
    assert (await client.get(path, headers=h)).json()["annotated_image_url"] is None
    other = await login(client, "fixtureother")
    assert (await client.get(path, headers=other)).status_code == 404
    assert (await client.delete(root + "/account", headers=h)).status_code == 200


async def test_storage_contract(client, db_session, monkeypatch):
    import app.media as media
    import app.api.v1.account as account

    calls = []

    class Store:
        def generate_presigned_url(self, op, Params, ExpiresIn):
            calls.append((op, Params["Key"], ExpiresIn))
            return "https://example.invalid/test"

        def delete_object(self, Bucket, Key):
            calls.append(("delete", Key))

    monkeypatch.setattr(account, "bucket", Store)
    monkeypatch.setattr(media, "bucket", Store)
    owner = await login(client, "owner")
    visitor = await login(client, "visitor")
    uid = (await client.get(root + "/users/me", headers=owner)).json()["id"]
    key = uid + "/test.jpg"
    row = ImageMetadata(
        user_id=uid,
        filename="test.jpg",
        file_path="r2:" + key,
        file_size_bytes=4,
        mime_type="image/jpeg",
        image_type="skin",
    )
    db_session.add(row)
    await db_session.commit()
    path = root + "/account/images/" + row.id
    assert (await client.get(path, headers=visitor)).status_code == 404
    assert (await client.get(path, headers=owner)).status_code == 200
    assert calls == [("get_object", key, 60)]
    assert (
        await client.delete(root + "/account/images", headers=owner)
    ).status_code == 200
    assert calls[-1] == ("delete", key)
    assert (await client.get(path, headers=owner)).status_code == 404


async def test_followup_is_local(monkeypatch):
    from app.llm.provider import EvidenceSelector

    async def forbidden(*args):
        raise AssertionError("Prior messages must stay local")

    monkeypatch.setattr(EvidenceSelector, "select", forbidden)
    result = await copilot.ainvoke(
        dict(
            query="why?",
            last="ceramides sunscreen",
            context={},
            external=True,
            evidence=True,
        )
    )
    assert result["citations"] and not result["external"]


async def test_validation_redacts_inputs(client):
    r = await client.post(
        root + "/auth/register", json=dict(email="x", password="abcd")
    )
    assert r.status_code == 422 and "abcd" not in r.text


async def test_personal_records(client):
    a = await login(client, "records")
    b = await login(client, "separate")
    key = "prod-001"
    note = {"review": "sample", "rating": 4, "saved": True}
    r = await client.put(root + "/me/products/" + key, headers=a, json=note)
    assert r.json()["rating"] == 4
    assert (await client.get(root + "/me/products", headers=b)).json() == []
    assert (await client.get(root + "/me/products", headers=a)).json()[0]["saved"]
    payload = {"morning": [key], "evening": []}
    assert (
        await client.post(root + "/routine", headers=a, json=payload)
    ).status_code == 200
    assert (await client.get(root + "/routine", headers=b)).json() is None
    assert (await client.get(root + "/routine", headers=a)).json()["morning"] == [key]
    await client.put(
        root + "/users/profile",
        headers=a,
        json={"care_preferences": {"sensitivities": ["glycerin"]}},
    )
    assert (
        await client.post(root + "/routine", headers=a, json=payload)
    ).status_code == 422
    await client.post(root + "/assistant/chat", headers=a, json={"message": "routine"})
    assert (await client.get(root + "/me/events", headers=a)).json()[0][
        "action"
    ] == "agent:routine"
    assert (await client.get(root + "/me/events", headers=b)).json() == []
    assert (await client.delete(root + "/account", headers=a)).status_code == 200


async def test_exfoliation(client):
    rows = (
        await client.post(
            root + "/products/ingredients/check",
            json={"label": "Retinol, Glycolic Acid"},
        )
    ).json()
    assert rows[0]["caution_source"].startswith("https://www.aad.org")
    assert "irritate" in rows[0]["caution"]


async def test_side_pose(monkeypatch):
    import numpy as np
    import app.ai.vision.registry as registry
    from app.ai.body.analyzer import body_analyzer

    points = np.zeros((33, 3))
    points[[7, 11, 12, 23, 27]] = [
        [120, 45, 0.95],
        [100, 100, 0.99],
        [103, 105, 0.8],
        [100, 200, 0.95],
        [100, 350, 0.92],
    ]
    monkeypatch.setattr(registry, "landmarks", lambda kind, img: points)
    buf = io.BytesIO()
    Image.fromarray(
        np.random.default_rng(13).integers(0, 255, (400, 400, 3), dtype=np.uint8)
    ).save(buf, "PNG")
    result = body_analyzer.analyze_pose(buf.getvalue(), "side")
    assert result["neck_inclination_deg"] == 20.0
    points[7, 2] = 0
    with pytest.raises(ValueError):
        body_analyzer.analyze_pose(buf.getvalue(), "side")


async def test_real_embeddings(monkeypatch):
    from pathlib import Path
    from app.rag.retriever import Retriever
    from app.rag.embeddings import embedding
    import json

    if not (Path(settings.MODEL_DIR) / "minilm.onnx").exists():
        pytest.skip("Run scripts/embeddings.py first")
    monkeypatch.setattr(settings, "EMBEDDING_PROVIDER", "minilm")
    retriever = Retriever()
    retriever.ingest_documents()
    assert len(json.loads(embedding("test"))) == 384
    assert (
        retriever.retrieve("protect against sunlight sunscreen")[1][0]["id"]
        == "sunscreen"
    )
    assert (
        retriever.retrieve("desk monitor", category="posture and ergonomics")[1][0][
            "id"
        ]
        == "desk"
    )


async def test_s3_roundtrip(monkeypatch):
    from moto import mock_aws
    import boto3
    from app import media

    with mock_aws():
        s3 = boto3.client("s3", region_name="us-east-1")
        s3.create_bucket(Bucket="skinfit-testing")
        monkeypatch.setattr(media, "bucket", lambda: s3)
        monkeypatch.setattr(settings, "R2_BUCKET", "skinfit-testing")
        buf = io.BytesIO()
        Image.new("RGB", (80, 80), "pink").save(buf, "PNG")
        row = media.save("tester", buf.getvalue())
        obj = s3.get_object(Bucket=settings.R2_BUCKET, Key=row.file_path[3:])
        assert obj["Body"].read().startswith(b"\xff\xd8")
        assert obj["CacheControl"] == "private,no-store"
        media.erase(row)
        assert s3.list_objects_v2(Bucket=settings.R2_BUCKET)["KeyCount"] == 0


@pytest.mark.parametrize("provider", ["openai", "gemini"])
async def test_provider_contract(monkeypatch, provider):
    import httpx, json
    from app.llm.provider import EvidenceSelector

    calls = []

    async def respond(self, url, **kwargs):
        calls.append(url)
        assert kwargs["json"]["model"] == "contract-test"
        return httpx.Response(
            429 if len(calls) == 1 else 200,
            request=httpx.Request("POST", url),
            json={"choices": [{"message": {"content": json.dumps({"index": 1})}}]},
        )

    monkeypatch.setattr(httpx.AsyncClient, "post", respond)
    monkeypatch.setattr(settings, "LLM_PROVIDER", provider)
    monkeypatch.setattr(settings, provider.upper() + "_API_KEY", "test-value")
    monkeypatch.setattr(settings, "LLM_MODEL", "contract-test")
    assert await EvidenceSelector().select("test", ["a", "b"]) == 1
    assert len(calls) == 2
    assert ("googleapis" in calls[0]) == (provider == "gemini")


async def test_sourced_languages(client):
    for language, fragment in [
        ("en", "sunscreen"),
        ("hi", "सनस्क्रीन"),
        ("hinglish", "chunein"),
    ]:
        r = await client.post(
            root + "/assistant/chat",
            json={"message": "sunscreen", "language": language},
        )
        msg = r.json()["message"]
        assert fragment in msg["content"] and msg["citations"]


async def test_markdown_review_draft(tmp_path):
    from scripts.prepare_sources import prepare

    path = tmp_path / "guide.md"
    path.write_text(
        "# Purpose\nRead the label.\n\nVerify the ingredients.", encoding="utf8"
    )
    rows = list(
        prepare(
            path,
            dict(
                title="Test",
                source="https://example.org",
                version=1,
                publisher="Test",
                review_date="2026-12-21",
                evidence="test",
                keywords="label",
                category="test",
            ),
        )
    )
    assert len(rows) == 2 and rows[0]["section"] == "Purpose"
