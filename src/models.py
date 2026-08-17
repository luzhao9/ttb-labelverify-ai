from dataclasses import dataclass


@dataclass
class CheckResult:
    field: str
    status: str
    detail: str

    def as_dict(self) -> dict:
        return {
            "Check": self.field,
            "Status": self.status,
            "Details": self.detail,
        }
