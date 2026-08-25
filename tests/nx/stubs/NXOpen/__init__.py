"""Adversarial NXOpen stub (mcp-nx testing pattern).

Deliberately awkward, LIKE THE REAL THING (behaviors measured live on
NX 2412):
  * Expression.Value is in PART BASE UNITS: an mm part reports forces in
    MILLI-newtons (a "11120 N" expression reads back 11_120_000)
  * SetUserAttribute raises TypeError for bools (SetBooleanUserAttribute
    is the only spelling)
  * an unknown bj_* expression exists in fixtures (must warn, not die)
  * Save() dumps state to STUB_STATE_OUT for the test to assert on

Configured via env:
  STUB_PART_JSON  — path to {"part_units": "mm"|"inch",
                             "expressions": [{"name","base_value"},...],
                             "attributes": {...}}
  STUB_STATE_OUT  — where Save() writes the final attribute state
"""

from __future__ import annotations

import json
import os


class _Enum:
    def __init__(self, **kw):
        self.__dict__.update(kw)


class Update:
    Option = _Enum(Now="Now", Later="Later")


class DisplayPartOption:
    AllowAdditional = "AllowAdditional"


class _Units:
    def __init__(self, name):
        self.Name = name


class _Expression:
    def __init__(self, name, base_value, display_unit=None):
        self.Name = name
        self.Value = base_value            # PART BASE UNITS, like real NX
        # display unit is a decoy on purpose: real NX reports the display
        # unit while .Value stays in base units
        self.Units = _Units(display_unit or "Newton")


class BasePart:
    SaveComponents = _Enum(TrueValue=True, FalseValue=False)
    CloseAfterSave = _Enum(TrueValue=True, FalseValue=False)
    Units = _Enum(Millimeters="Millimeters", Inches="Inches")


class _Part:
    def __init__(self, spec: dict):
        self.Expressions = [
            _Expression(e["name"], e["base_value"], e.get("unit"))
            for e in spec.get("expressions", [])
        ]
        self._attrs: dict[str, object] = dict(spec.get("attributes", {}))
        self.Leaf = spec.get("leaf", "stub_part")
        self.PartUnits = (BasePart.Units.Inches
                          if spec.get("part_units") == "inch"
                          else BasePart.Units.Millimeters)

    # -- attributes ------------------------------------------------------
    def SetUserAttribute(self, title, index, value, option):
        if option != "Now":
            raise TypeError("stub requires Update.Option.Now")
        if isinstance(value, bool):
            # real NX 2412: no bool overload (TypeError, measured live)
            raise TypeError("No overload matches these arguments (bool)")
        self._attrs[title] = value

    def SetBooleanUserAttribute(self, title, index, value, option):
        if option != "Now":
            raise TypeError("stub requires Update.Option.Now")
        self._attrs[title] = bool(value)

    def GetStringUserAttribute(self, title, index):
        v = self._attrs.get(title)
        if v is None:
            raise RuntimeError(f"attribute {title} not found")
        return str(v)

    def GetIntegerUserAttribute(self, title, index):
        v = self._attrs.get(title)
        if v is None:
            raise RuntimeError(f"attribute {title} not found")
        return int(v)

    def Save(self, save_components, close_after):
        out = os.environ.get("STUB_STATE_OUT")
        if out:
            with open(out, "w", encoding="utf-8") as fh:
                json.dump({"attributes": {k: v for k, v in
                                          self._attrs.items()}}, fh,
                          default=str)


class _Parts:
    def __init__(self, part):
        self.Work = part

    def OpenActiveDisplay(self, path, option):
        return self.Work, None


class _ListingWindow:
    def Open(self):
        pass

    def WriteFullline(self, text):
        print(text)


class _LogFile:
    def WriteLine(self, text):
        pass


class Session:
    MarkVisibility = _Enum(Visible="Visible", Invisible="Invisible")
    _instance = None

    def __init__(self):
        spec_path = os.environ.get("STUB_PART_JSON")
        spec = {}
        if spec_path and os.path.exists(spec_path):
            with open(spec_path, encoding="utf-8") as fh:
                spec = json.load(fh)
        part = _Part(spec)
        self.Parts = _Parts(part)
        self.IsBatch = True
        self.ListingWindow = _ListingWindow()
        self.LogFile = _LogFile()
        self._marks = []
        self._undone = []

    @classmethod
    def GetSession(cls):
        if cls._instance is None:
            cls._instance = Session()
        return cls._instance

    def SetUndoMark(self, visibility, name):
        mark = len(self._marks)
        self._marks.append((name, dict(self.Parts.Work._attrs)))
        return mark

    def UndoToMark(self, mark, name):
        label, snapshot = self._marks[mark]
        self.Parts.Work._attrs = dict(snapshot)
        self._undone.append(label)
