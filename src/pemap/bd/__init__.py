"""
Supabase integration for PEMAP pipeline data persistence.

Provides client connection, repository pattern, and pipeline integration
for storing and retrieving all pipeline data from the PEMAP schema in Supabase.

Key classes:
    - ClienteSupabase:     Singleton Supabase client
    - RepositorioPEMAP:    CRUD operations for all 10 domains
    - IntegradorSupabase:  Auto-persists pipeline execution to Supabase
"""

from pemap.bd.cliente import ClienteSupabase, obter_cliente
from pemap.bd.repositorio import RepositorioPEMAP
from pemap.bd.integracao import IntegradorSupabase

__all__ = [
    "ClienteSupabase",
    "obter_cliente",
    "RepositorioPEMAP",
    "IntegradorSupabase",
]
