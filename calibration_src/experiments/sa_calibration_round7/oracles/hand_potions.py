"""Audit the inherited fields and the complete v43 queued-drink convention."""
from . import queued
from ..selection_inventory.queued_drinks import audit


def audit_frame(frame):
    return queued.dome.audit_frame(queued.prefix(frame))+audit.audit_frame(frame)


def audit_transition(before,action,after):
    return queued.dome.audit_transition(queued.prefix(before),action,queued.prefix(after))+audit.audit_transition(before,action,after)
