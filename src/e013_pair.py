"""Optional read-only prepared pair of nominal Earth-local reference frames."""
from dataclasses import dataclass
from src.frame_mapping import EarthLocal

@dataclass(frozen=True, slots=True)
class LocalPair:
    source: EarthLocal
    target: EarthLocal

    def __post_init__(self):
        if type(self.source) is not EarthLocal or type(self.target) is not EarthLocal:
            raise ValueError('frame type')
        if self.source.stamp != self.target.stamp:
            raise ValueError('frame stamp mismatch')

    def convert(self, enu, stamp):
        return self.target.to_enu(self.source.to_ecef(enu, stamp), stamp)

    def inverse(self, enu, stamp):
        return self.source.to_enu(self.target.to_ecef(enu, stamp), stamp)
