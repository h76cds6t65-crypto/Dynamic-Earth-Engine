"""Candidate JSONL encoder for the fixed-grid research ledger."""
from dataclasses import fields
import json

from src.mixed_bed_candidate import Column, Receipt
from src.mixed_ledger_candidate import encode
from src.mixed_shear_candidate import Stress


_RECORD_FIELDS = {record: tuple(field.name for field in fields(record))
                  for record in (Column, Receipt, Stress)}


def encode_record(value):
    names = _RECORD_FIELDS.get(type(value))
    if names is None:
        return encode(value)
    # The JSON encoder visits nested records and fractions. Only declared
    # fields belong to the wire format, including for deserialized objects.
    return {name: getattr(value, name) for name in names}


def canonical_line(value):
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"),
                         allow_nan=False, default=encode_record)
    return (payload + "\n").encode("utf-8")
