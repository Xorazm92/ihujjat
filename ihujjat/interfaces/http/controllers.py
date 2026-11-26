"""REST controllerlar: HTTP so‘rovini use-case chaqiruviga o‘giradi. Biznes mantiq yo‘q.

Ochiq (mehmon uchun): katalog, shablon, jonli ko‘rinish, matndan avtoto‘ldirish, huquqiy matnlar.
Kirish talab qiladi: Word yaratish, firmalar, arxiv, hamyon, profil, maxfiylik, maxsus bo‘lim.
Boshqaruv (/api/admin/*): huquqlar AdminService ichida bot qoidalari bilan tekshiriladi.
"""
from __future__ import annotations

import time

from ... import __version__
from ...application.account import AccountService
from ...application.admin import AdminService
from ...application.auth import SESSION_TTL, AuthService
from ...application.catalog import CatalogService
from ...application.studio import StudioService
from ...domain.errors import NotFound
from .router import Request, Response, Router

DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
COOKIE = "ih_session"


def _seq(value: str) -> int:
    if not value.isdigit():
        raise NotFound("Hujjat topilmadi.")
    return int(value)


def _cookie(req: Request, value: str, max_age: int) -> str:
    secure = "; Secure" if req.secure else ""
    return f"{COOKIE}={value}; Path=/; Max-Age={max_age}; HttpOnly; SameSite=Lax{secure}"


def build_router(catalog: CatalogService, studio: StudioService, account: AccountService, auth: AuthService,
                 admin: AdminService | None = None, probe=None) -> Router:
    r = Router()
    started = time.time()
    me_ = lambda req: auth.require(req.user)  # noqa: E731
    owner_ = lambda req: req.user.id if req.user is not None else None  # noqa: E731

    @r.get("/api/health")
    def health(_: Request) -> Response:
        checks = probe() if probe else {}
        healthy = checks.get("db", "ok") == "ok"
        return Response.json({"ok": healthy, "version": __version__, "uptime": round(time.time() - started),
                              "auth": auth.mode, "checks": checks}, status=200 if healthy else 503)

    # --- kirish ---
    @r.get("/api/me")
    def me(req: Request) -> Response:
        if req.user is None:
            return Response.json({"guest": True, "auth": auth.mode})
        return Response.json({**account.me(req.user), "auth": auth.mode})

    @r.post("/api/auth/telegram/start")
    def login_start(req: Request) -> Response:
        return Response.json(auth.start_login(req.client, req.headers.get("user-agent", "")))

    @r.get("/api/auth/telegram/poll")
    def login_poll(req: Request) -> Response:
        state, user, token = auth.poll_login(req.arg("nonce"))
        response = Response.json({"state": state, "user": user.to_dict() if user else None})
        if token:
            response.headers["Set-Cookie"] = _cookie(req, token, SESSION_TTL)
        return response

    @r.post("/api/auth/logout")
    def logout(req: Request) -> Response:
        auth.logout(req.cookies.get(COOKIE))
        response = Response.json({})
        response.headers["Set-Cookie"] = _cookie(req, "", 0)
        return response

    # --- katalog ---
    @r.get("/api/catalog/tree")
    def tree(_: Request) -> Response:
        return Response.json(catalog.tree())

    @r.get("/api/catalog/documents")
    def documents(req: Request) -> Response:
        return Response.json(catalog.search(req.arg("q"), req.arg("node"), req.int_arg("page", 1),
                                            req.int_arg("limit", 24), req.arg("sort")))

    @r.get("/api/catalog/documents/{doc_id}")
    def document(req: Request) -> Response:
        return Response.json({"document": catalog.get(req.params["doc_id"]).to_dict()})

    # --- studiya ---
    @r.get("/api/templates/{doc_id}")
    def template(req: Request) -> Response:
        return Response.json({"template": studio.describe(req.params["doc_id"], owner_(req))})

    @r.post("/api/templates/{doc_id}/preview")
    def preview(req: Request) -> Response:
        body = req.json()
        return Response.json(studio.preview(req.params["doc_id"], body.get("answers", {}), owner_(req),
                                            str(body.get("issuer", ""))))

    @r.post("/api/templates/{doc_id}/validate")
    def validate(req: Request) -> Response:
        return Response.json(studio.validate(req.params["doc_id"], req.json().get("answers", {}), owner_(req)))

    @r.post("/api/templates/{doc_id}/autofill")
    def autofill(req: Request) -> Response:
        body = req.json()
        owner = req.user.id if req.user is not None else None
        return Response.json(studio.autofill(req.params["doc_id"], str(body.get("role", "")),
                                             str(body.get("company_id", "")), str(body.get("text", "")), owner))

    @r.post("/api/templates/{doc_id}/generate")
    def generate(req: Request) -> Response:
        user = me_(req)
        body = req.json()
        return Response.json(studio.generate(user.id, req.params["doc_id"], body.get("answers", {}),
                                             str(body.get("request_key", "")), str(body.get("company_id", "")),
                                             str(body.get("role", "")), str(body.get("issuer", "")),
                                             body.get("send_telegram") is True), status=201)

    # --- firmalar ---
    @r.get("/api/companies")
    def companies(req: Request) -> Response:
        return Response.json({"companies": account.companies(me_(req).id)})

    @r.post("/api/companies")
    def create_company(req: Request) -> Response:
        return Response.json({"company": account.save_company(me_(req).id, req.json())}, status=201)

    @r.put("/api/companies/{company_id}")
    def update_company(req: Request) -> Response:
        return Response.json({"company": account.save_company(me_(req).id, req.json(), req.params["company_id"])})

    @r.delete("/api/companies/{company_id}")
    def delete_company(req: Request) -> Response:
        account.delete_company(me_(req).id, req.params["company_id"])
        return Response.json({})

    @r.post("/api/requisites/parse")
    def parse(req: Request) -> Response:
        return Response.json(account.parse_requisites(str(req.json().get("text", ""))))

    # --- arxiv ---
    @r.get("/api/archive")
    def archive(req: Request) -> Response:
        return Response.json({"documents": account.archive(me_(req).id)})

    @r.get("/api/archive/{seq}")
    def archive_detail(req: Request) -> Response:
        return Response.json({"document": account.archive_detail(me_(req).id, _seq(req.params["seq"]))})

    @r.get("/api/archive/{seq}/download")
    def download(req: Request) -> Response:
        data, filename = account.archive_file(me_(req).id, _seq(req.params["seq"]))
        return Response.file(data, filename, DOCX)

    # --- hamyon ---
    @r.get("/api/wallet")
    def wallet(req: Request) -> Response:
        return Response.json(account.wallet(me_(req)))

    @r.post("/api/wallet/topup")
    def topup(req: Request) -> Response:
        return Response.json(account.topup(me_(req), req.json().get("amount")))

    @r.post("/api/archive/{seq}/pay")
    def archive_pay(req: Request) -> Response:
        return Response.json(account.pay_document(me_(req).id, _seq(req.params["seq"])))

    @r.post("/api/archive/{seq}/telegram")
    def archive_telegram(req: Request) -> Response:
        return Response.json(account.send_to_telegram(me_(req).id, _seq(req.params["seq"])))

    @r.get("/api/legal/{kind}")
    def legal(req: Request) -> Response:
        return Response.json(account.legal(req.params["kind"]))

    # --- profil, maxfiylik, maxsus bo‘lim ---
    @r.get("/api/profile")
    def profile(req: Request) -> Response:
        return Response.json(account.profile(me_(req)))

    @r.put("/api/profile")
    def save_profile(req: Request) -> Response:
        return Response.json(account.save_profile(me_(req), req.json()))

    @r.get("/api/privacy")
    def privacy(req: Request) -> Response:
        return Response.json(account.privacy(me_(req)))

    @r.post("/api/privacy/requests")
    def privacy_request(req: Request) -> Response:
        return Response.json(account.privacy_request(me_(req), req.json().get("kind")), status=201)

    @r.get("/api/special")
    def special(req: Request) -> Response:
        return Response.json(account.special(me_(req)))

    @r.post("/api/special/request")
    def special_request(req: Request) -> Response:
        return Response.json(account.special_request(me_(req)))

    if admin is not None:
        _admin_routes(r, admin, me_)
    return r


def _admin_routes(r: Router, admin: AdminService, me_) -> None:
    """Boshqaruv paneli. Huquqlar har chaqiruvda AdminService ichida tekshiriladi."""

    @r.get("/api/admin/overview")
    def overview(req: Request) -> Response:
        return Response.json(admin.overview(me_(req)))

    @r.get("/api/admin/users")
    def users(req: Request) -> Response:
        return Response.json(admin.users(me_(req), req.arg("q"), req.int_arg("page", 1)))

    @r.post("/api/admin/credit")
    def credit(req: Request) -> Response:
        return Response.json(admin.credit(me_(req), req.json()), status=201)

    @r.get("/api/admin/templates")
    def templates(req: Request) -> Response:
        return Response.json(admin.templates(me_(req)))

    @r.post("/api/admin/templates/analyze")
    def analyze(req: Request) -> Response:
        return Response.json(admin.analyze_template(me_(req), req.json()))

    @r.post("/api/admin/templates")
    def publish(req: Request) -> Response:
        return Response.json(admin.publish_template(me_(req), req.json()), status=201)

    @r.get("/api/admin/templates/sample")
    def sample(req: Request) -> Response:
        data, name = admin.sample(me_(req))
        return Response.file(data, name, DOCX)

    @r.get("/api/admin/admins")
    def admins(req: Request) -> Response:
        return Response.json(admin.admins(me_(req)))

    @r.post("/api/admin/admins")
    def add_admin(req: Request) -> Response:
        return Response.json(admin.add_admin(me_(req), req.json()), status=201)

    @r.put("/api/admin/admins/{user_id}")
    def admin_permissions(req: Request) -> Response:
        return Response.json(admin.set_permissions(me_(req), req.params["user_id"], req.json()))

    @r.delete("/api/admin/admins/{user_id}")
    def remove_admin(req: Request) -> Response:
        return Response.json(admin.remove_admin(me_(req), req.params["user_id"]))

    @r.get("/api/admin/broadcasts")
    def broadcasts(req: Request) -> Response:
        return Response.json(admin.broadcasts(me_(req)))

    @r.post("/api/admin/broadcasts")
    def create_broadcast(req: Request) -> Response:
        return Response.json(admin.create_broadcast(me_(req), req.json()), status=201)

    @r.get("/api/admin/special")
    def special_access(req: Request) -> Response:
        return Response.json(admin.special_access(me_(req)))

    @r.post("/api/admin/special")
    def grant_special(req: Request) -> Response:
        return Response.json(admin.grant_special(me_(req), req.json()))

    @r.put("/api/admin/special/{user_id}")
    def decide_special(req: Request) -> Response:
        return Response.json(admin.decide_special(me_(req), req.params["user_id"], req.json()))

    @r.get("/api/admin/archive")
    def archive(req: Request) -> Response:
        return Response.json(admin.archive(me_(req)))

    @r.post("/api/admin/archive/check")
    def check_channel(req: Request) -> Response:
        return Response.json(admin.check_channel(me_(req), req.json()))

    @r.post("/api/admin/archive/channel")
    def bind_channel(req: Request) -> Response:
        return Response.json(admin.bind_channel(me_(req), req.json()))

    @r.post("/api/admin/archive/{seq}/retry")
    def retry(req: Request) -> Response:
        return Response.json(admin.retry_archive(me_(req), req.params["seq"]))

    @r.get("/api/admin/privacy")
    def privacy_requests(req: Request) -> Response:
        return Response.json(admin.privacy_requests(me_(req)))

    @r.put("/api/admin/privacy/{request_id}")
    def resolve_privacy(req: Request) -> Response:
        return Response.json(admin.resolve_privacy(me_(req), req.params["request_id"], req.json()))
