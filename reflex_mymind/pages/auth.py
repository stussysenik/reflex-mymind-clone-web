"""Login and signup — a single centred form, two entry points."""

from __future__ import annotations

import reflex as rx

from .. import theme
from ..state import AuthState

_FIELD = {
    "background": theme.SURFACE,
    "border": f"1px solid {theme.BORDER}",
    "border_radius": "10px",
    "padding": "12px 14px",
    "font_size": "15px",
    "color": theme.INK,
    "width": "100%",
    "outline": "none",
}


def _auth_form(
    title: str, cta: str, on_submit, on_key, alt_text: str, alt_link: str, alt_route: str
) -> rx.Component:
    return rx.center(
        rx.vstack(
            rx.hstack(
                rx.box(width="26px", height="26px", border_radius="8px", background=theme.ACCENT),
                rx.text("mind", font_size="22px", font_weight="700", letter_spacing="-0.02em"),
                spacing="2",
                align="center",
                margin_bottom="8px",
            ),
            rx.text(title, font_size="24px", font_weight="600", color=theme.INK),
            rx.text(
                "Your private place to keep everything.",
                font_size="14px",
                color=theme.INK_SOFT,
                margin_bottom="20px",
            ),
            rx.input(
                value=AuthState.email,
                on_change=AuthState.set_email,
                placeholder="Email",
                type="email",
                style=_FIELD,
            ),
            rx.input(
                value=AuthState.password,
                on_change=AuthState.set_password,
                placeholder="Password",
                type="password",
                on_key_down=on_key,
                style=_FIELD,
            ),
            rx.cond(
                AuthState.error != "",
                rx.text(AuthState.error, color="#c0564f", font_size="13px", width="100%"),
                rx.fragment(),
            ),
            rx.button(
                rx.cond(
                    AuthState.loading,
                    rx.icon("loader", size=16, class_name="mm-spin"),
                    rx.text(cta),
                ),
                on_click=on_submit,
                disabled=AuthState.loading,
                background=theme.INK,
                color=theme.SURFACE,
                width="100%",
                height="44px",
                border_radius="10px",
                font_size="15px",
                font_weight="500",
                margin_top="4px",
            ),
            rx.hstack(
                rx.text(alt_text, font_size="13px", color=theme.INK_SOFT),
                rx.link(
                    alt_link, href=alt_route, font_size="13px", color=theme.INK, font_weight="500"
                ),
                spacing="1",
                margin_top="8px",
            ),
            spacing="3",
            width="100%",
            max_width="380px",
            background=theme.SURFACE_ALT,
            border=f"1px solid {theme.BORDER}",
            border_radius="18px",
            padding="36px 32px",
            box_shadow=theme.SHADOW,
        ),
        min_height="100vh",
        width="100%",
        background=theme.BG,
        font_family=theme.FONT,
        padding="24px",
    )


def login_page() -> rx.Component:
    return _auth_form(
        "Welcome back",
        "Sign in",
        AuthState.sign_in,
        AuthState.signin_on_key,
        "New here?",
        "Create an account",
        "/signup",
    )


def signup_page() -> rx.Component:
    return _auth_form(
        "Create your mind",
        "Sign up",
        AuthState.sign_up,
        AuthState.signup_on_key,
        "Already have one?",
        "Sign in",
        "/login",
    )
