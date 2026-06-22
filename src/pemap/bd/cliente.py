"""
Supabase client connection for PEMAP.

Manages the connection to the Supabase instance and provides
a singleton client accessor.

Environment variables required:
    PEMAP_SUPABASE_URL      — Supabase project URL (e.g., https://xxx.supabase.co)
    PEMAP_SUPABASE_KEY      — Supabase anon/service key

Alternatively, uses SUPABASE_URL and SUPABASE_KEY (standard naming).
"""

from __future__ import annotations

import os
from typing import Any, Optional

try:
    from supabase import create_client, Client
    SUPABASE_DISPONIVEL = True
except ImportError:
    SUPABASE_DISPONIVEL = False
    Client = Any  # Type alias for when supabase-py isn't installed


class ClienteSupabase:
    """Wrapper around the Supabase client for PEMAP.

    Provides connection management and table access helpers.
    All tables are in the 'pemap' schema.
    """

    _instancia: Optional["ClienteSupabase"] = None

    def __init__(self, url: str | None = None, key: str | None = None):
        """Initialize the Supabase client.

        Args:
            url: Supabase project URL. Defaults to env PEMAP_SUPABASE_URL.
            key: Supabase API key. Defaults to env PEMAP_SUPABASE_KEY.
        """
        if not SUPABASE_DISPONIVEL:
            raise ImportError(
                "supabase-py não está instalado. Execute: pip install supabase"
            )

        url = url or os.environ.get("PEMAP_SUPABASE_URL") or os.environ.get("SUPABASE_URL")
        key = key or os.environ.get("PEMAP_SUPABASE_KEY") or os.environ.get("SUPABASE_KEY")

        if not url or not key:
            raise ValueError(
                "URL e chave do Supabase são obrigatórias. "
                "Defina PEMAP_SUPABASE_URL e PEMAP_SUPABASE_KEY no ambiente."
            )

        self._cliente: Client = create_client(url, key)
        self._url = url

    @property
    def cliente(self) -> Client:
        """The raw Supabase client instance."""
        return self._cliente

    @property
    def url(self) -> str:
        """The Supabase project URL."""
        return self._url

    def tabela(self, nome: str):
        """Get a table query builder for a table in the pemap schema.

        Args:
            nome: Table name (without schema prefix)

        Returns:
            Supabase query builder for pemap.<nome>
        """
        return self._cliente.table(f"pemap.{nome}")

    def rpc(self, funcao: str, params: dict | None = None):
        """Call a PostgreSQL function via RPC.

        Args:
            funcao: Function name
            params: Parameters dict
        """
        return self._cliente.rpc(funcao, params or {})

    @classmethod
    def obter_instancia(cls) -> "ClienteSupabase":
        """Get or create the singleton instance."""
        if cls._instancia is None:
            cls._instancia = cls()
        return cls._instancia

    @classmethod
    def resetar_instancia(cls) -> None:
        """Reset the singleton (useful for testing)."""
        cls._instancia = None

    def __repr__(self) -> str:
        return f"ClienteSupabase(url='{self._url}')"


def obter_cliente() -> ClienteSupabase:
    """Convenience function to get the singleton Supabase client.

    Returns:
        ClienteSupabase instance

    Raises:
        ImportError: If supabase-py is not installed
        ValueError: If environment variables are not set
    """
    return ClienteSupabase.obter_instancia()
