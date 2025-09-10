"""
Backward-compatible shim for MyMind triggers.
The implementation has moved to the `mymind_save` package so that
URL providers (restore_fabric, restore_raindrop) stay focused only on URLs.
"""
from mymind_save import (
    trigger_mymind_save_os,
    trigger_mymind_save_in_page,
)

__all__ = [
    "trigger_mymind_save_os",
    "trigger_mymind_save_in_page",
]
