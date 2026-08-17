"""Small, credential-safe boundary around the optional PandaData SDK."""

from __future__ import annotations

import importlib
import os
from collections.abc import Mapping, Sequence
from typing import Any

from .errors import GatewayError

_USERNAME_VARIABLE = "PANDA_DATA_USERNAME"
_PASSWORD_VARIABLE = "PANDA_DATA_PASSWORD"
_RETRYABLE_ERRORS = (ConnectionError, TimeoutError, OSError)


def _load_sdk() -> Any:
    """Load the optional SDK only when an online gateway is requested."""
    try:
        return importlib.import_module("panda_data")
    except ImportError as exc:
        raise GatewayError("PandaData SDK is unavailable") from exc


def _authenticated_sdk(sdk: Any, username: str, password: str) -> Any:
    """Build or authenticate a client without returning credentials to callers."""
    for name in ("PandaData", "Client"):
        client_type = getattr(sdk, name, None)
        if client_type is not None:
            try:
                return client_type(username=username, password=password)
            except TypeError:
                return client_type(username, password)

    for name in ("login", "set_token"):
        login = getattr(sdk, name, None)
        if callable(login):
            login(username, password)
            return sdk

    return sdk


def _symbols(symbols: Sequence[str] | str) -> str:
    if isinstance(symbols, str):
        return symbols
    return ",".join(str(symbol) for symbol in symbols)


class PandaDataGateway:
    """Credential-safe, retry-bounded access to PandaData interfaces.

    The gateway deliberately returns SDK responses unchanged. Normalization and
    point-in-time decisions belong to the domain layer, not this network edge.
    """

    def __init__(
        self,
        sdk: Any,
        username: str,
        password: str,
        *,
        max_retries: int = 2,
    ) -> None:
        if max_retries < 0:
            raise ValueError("max_retries must be non-negative")
        self._sdk = sdk
        self._max_retries = max_retries

    @classmethod
    def from_environment(
        cls,
        environ: Mapping[str, str] | None = None,
        *,
        max_retries: int = 2,
    ) -> PandaDataGateway:
        values = os.environ if environ is None else environ
        username = values.get(_USERNAME_VARIABLE, "")
        password = values.get(_PASSWORD_VARIABLE, "")
        if not username or not password:
            raise GatewayError("PandaData credentials are required")
        try:
            sdk = _authenticated_sdk(_load_sdk(), username, password)
        except Exception as exc:
            raise GatewayError("PandaData SDK initialization failed") from exc
        return cls(sdk, username, password, max_retries=max_retries)

    def _request(self, interface: str, date_range: str, **kwargs: object) -> Any:
        method = getattr(self._sdk, interface, None)
        if not callable(method):
            raise GatewayError(f"PandaData interface {interface} is unavailable for {date_range}")

        for attempt in range(self._max_retries + 1):
            try:
                return method(**kwargs)
            except _RETRYABLE_ERRORS:
                if attempt == self._max_retries:
                    break
            except Exception:  # noqa: BLE001 - SDK failures must be sanitized at the boundary.
                break
        raise GatewayError(f"PandaData {interface} failed for {date_range}")

    def trade_calendar(self, start_date: str, end_date: str) -> Any:
        return self._request(
            "get_trade_cal",
            f"{start_date}..{end_date}",
            start_date=start_date,
            end_date=end_date,
        )

    def trade_list(self, date: str) -> Any:
        return self._request("get_trade_list", date, date=date)

    def stock_bars(self, symbols: Sequence[str] | str, start_date: str, end_date: str) -> tuple[Any, Any]:
        symbol = _symbols(symbols)
        date_range = f"{start_date}..{end_date}"
        raw = self._request(
            "get_stock_daily",
            date_range,
            symbol=symbol,
            start_date=start_date,
            end_date=end_date,
        )
        adjusted = self._request(
            "get_stock_daily_pre",
            date_range,
            symbol=symbol,
            start_date=start_date,
            end_date=end_date,
        )
        return raw, adjusted

    def stock_detail(self, symbols: Sequence[str] | str) -> Any:
        return self._request("get_stock_detail", _symbols(symbols), symbol=_symbols(symbols))

    def status_changes(self, symbols: Sequence[str] | str, start_date: str, end_date: str) -> Any:
        return self._request(
            "get_stock_status_change",
            f"{start_date}..{end_date}",
            symbol=_symbols(symbols),
            start_date=start_date,
            end_date=end_date,
        )

    def industry_constituents(self, start_date: str, end_date: str) -> Any:
        return self._request(
            "get_industry_constituents",
            f"{start_date}..{end_date}",
            start_date=start_date,
            end_date=end_date,
        )

    def industry_detail(self) -> Any:
        return self._request("get_industry_detail", "all dates")

    def share_float(self, symbols: Sequence[str] | str, start_date: str, end_date: str) -> Any:
        return self._request(
            "get_share_float",
            f"{start_date}..{end_date}",
            symbol=_symbols(symbols),
            start_date=start_date,
            end_date=end_date,
        )
