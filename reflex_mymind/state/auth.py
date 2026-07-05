"""Auth state — the JWT lifecycle and the login/signup forms.

`AuthState` owns the JWT; the feature states (`BoardState`, `SearchState`,
`GraphState`) read it via ``get_state`` and call the stateless
:mod:`reflex_mymind.api` client. The only cross-state references here live inside
``_reset_session`` and are imported locally to keep the auth ⇄ board import acyclic.
"""

from __future__ import annotations

import reflex as rx

from .. import api


class AuthState(rx.State):
    """JWT lifecycle + the login/signup forms."""

    token: str = rx.LocalStorage("", name="mm_token", sync=True)
    email: str = ""
    password: str = ""
    error: str = ""
    loading: bool = False

    @rx.var
    def authed(self) -> bool:
        return bool(self.token)

    @rx.event
    def set_email(self, v: str):
        self.email = v

    @rx.event
    def set_password(self, v: str):
        self.password = v

    @rx.event
    def require_auth(self):
        """`on_load` guard for protected pages."""
        if not self.token:
            return rx.redirect("/login")

    @rx.event
    def redirect_if_authed(self):
        if self.token:
            return rx.redirect("/")

    async def _submit(self, fn) -> None:
        self.error = ""
        if not self.email or not self.password:
            self.error = "Email and password are required."
            return
        self.loading = True
        try:
            self.token = await fn(self.email, self.password)
            self.password = ""
            await self._reset_session()
        except api.ApiError as exc:
            self.error = exc.message or "Authentication failed."
        finally:
            self.loading = False

    async def _reset_session(self) -> None:
        """Clear board/search state so a fresh login starts on a clean slate.

        Reflex persists backend state per client token across sign-out/in, so
        stale filters or cards would otherwise leak between accounts.
        """
        from .board import BoardState
        from .search import SearchState

        board = await self.get_state(BoardState)
        board.cards = []
        board.view = "active"
        board.type_filter = ""
        board.tag_filter = ""
        search = await self.get_state(SearchState)
        search.query = ""
        search.results = []
        search.searched = False

    @rx.event
    async def sign_in(self):
        await self._submit(api.signin)
        if self.token:
            return rx.redirect("/")

    @rx.event
    async def sign_up(self):
        await self._submit(api.signup)
        if self.token:
            return rx.redirect("/")

    @rx.event
    async def signin_on_key(self, key: str):
        if key == "Enter":
            return AuthState.sign_in

    @rx.event
    async def signup_on_key(self, key: str):
        if key == "Enter":
            return AuthState.sign_up

    @rx.event
    async def sign_out(self):
        self.token = ""
        self.email = ""
        await self._reset_session()
        return rx.redirect("/login")
