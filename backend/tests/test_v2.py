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
