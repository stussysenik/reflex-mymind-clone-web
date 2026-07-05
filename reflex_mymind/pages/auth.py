"""Login and signup — a single centred form, two entry points."""

from __future__ import annotations

import reflex as rx

from .. import theme
from ..state import AuthState

_FIELD = {
    "background": theme.SURFACE,
    "border": f"1px solid {theme.BORDER}",
    "border_radius": theme.RADIUS,
    "padding": "0 14px",
    "height": "46px",
    "font_family": theme.MONO,
    "font_size": theme.TEXT_SM,
    "line_height": "1.5",
    "color": theme.INK,
    "width": "100%",
    "outline": "none",
    "box_sizing": "border-box",
}


def _auth_form(
    title: str, cta: str, on_submit, on_key, alt_text: str, alt_link: str, alt_route: str
) -> rx.Component:
    return rx.center(
        rx.vstack(
            rx.hstack(
                rx.box(
                    width="26px",
                    height="26px",
                    border_radius=theme.RADIUS_SM,
                    background=theme.ACCENT,
                ),
                rx.text(
                    "mind",
                    font_size=theme.TEXT_XL,
                    font_weight=theme.WEIGHT_BOLD,
                    letter_spacing="-0.02em",
                ),
                spacing="2",
                align="center",
                margin_bottom="8px",
            ),
            rx.text(title, font_size=theme.TEXT_XL, font_weight=theme.WEIGHT_SEMI, color=theme.INK),
            rx.text(
                "Your private place to keep everything.",
                font_size=theme.TEXT_SM,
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
                rx.text(AuthState.error, color=theme.DANGER, font_size=theme.TEXT_SM, width="100%"),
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
                border_radius=theme.RADIUS,
                font_size=theme.TEXT_BODY,
                font_weight=theme.WEIGHT_MEDIUM,
                margin_top="4px",
            ),
            rx.hstack(
                rx.text(alt_text, font_size=theme.TEXT_SM, color=theme.INK_SOFT),
                rx.link(
                    alt_link,
                    href=alt_route,
                    font_size=theme.TEXT_SM,
                    color=theme.INK,
                    font_weight=theme.WEIGHT_MEDIUM,
                ),
                spacing="1",
                margin_top="8px",
            ),
            spacing="3",
            width="100%",
            max_width="380px",
            background=theme.SURFACE_ALT,
            border=f"1px solid {theme.BORDER}",
            border_radius=theme.RADIUS,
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
