import argparse
import binascii
import csv
import hashlib
import math
import re
import struct
import tempfile
import unicodedata
import xml.etree.ElementTree as ET
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "metadata" / "pairing_manifest.csv"
DATASETS = ("Brugada_N_HL", "BS_HL")
FIELDS = (
    "pair_id", "dataset", "ecg_path", "xml_path", "canonical_patient_id",
    "ecg_patient_id", "xml_patient_id", "ecg_date", "xml_date", "status",
    "confidence", "reason", "ecg_bytes", "xml_bytes", "candidate_paths",
    "ecg_start", "xml_start",
)


def normalize_id(value):
    value = "".join(c for c in value.upper() if not unicodedata.combining(c))
    match = re.match(r"^([A-Z]{2,3})[_ ]?([0-9]{4,5})(?![0-9])", value.strip())
    return "".join(match.groups()) if match else ""


@dataclass(frozen=True)
class Recording:
    raw_id: str
    start: datetime
    channels: int
    duration: float
    id_bytes: bytes = b""

    @property
    def patient_id(self):
        return normalize_id(self.raw_id)


def read_ecg(path):
    with path.open("rb") as handle:
        fixed = handle.read(522)
        if len(fixed) != 522 or fixed[:8] != b"ISHNE1.0":
            raise ValueError("Invalid ISHNE header")
        variable_size, samples, variable_offset, signal_offset = struct.unpack_from("<4i", fixed, 10)
        if (variable_size < 0 or signal_offset != 522 + variable_size
                or (variable_size and variable_offset != 522)
                or signal_offset > path.stat().st_size):
            raise ValueError("Invalid ISHNE offsets")
        checksum = binascii.crc_hqx(fixed[10:], 0xFFFF)
        remaining = variable_size
        while remaining:
            chunk = handle.read(min(remaining, 64 * 1024))
            if not chunk:
                raise ValueError("Truncated ISHNE header")
            remaining -= len(chunk)
            checksum = binascii.crc_hqx(chunk, checksum)
        if checksum != struct.unpack_from("<H", fixed, 8)[0]:
            raise ValueError("Invalid ISHNE header checksum")

    day, month, year = struct.unpack_from("<3h", fixed, 138)
    hour, minute, second, channels = struct.unpack_from("<4h", fixed, 150)
    rate = struct.unpack_from("<h", fixed, 272)[0]
    payload = path.stat().st_size - signal_offset
    if min(samples, channels, rate) <= 0 or payload not in (2 * samples, 2 * samples * channels):
        raise ValueError("Invalid ISHNE signal size")
    if payload % (2 * channels):
        raise ValueError("Incomplete ISHNE sample frame")
    raw_bytes = fixed[108:128].split(b"\0", 1)[0]
    return Recording(
        raw_bytes.decode("cp1255", errors="replace").strip(),
        datetime(year, month, day, hour, minute, second),
        channels, payload / (2 * channels * rate), raw_bytes,
    )


def read_xml(path):
    root = ET.parse(path).getroot()
    if root.tag != "ArrhythmiaExport":
        raise ValueError("Unexpected XML type")
    start = datetime.fromisoformat(root.findtext("./RecordingInformation/StartTime", ""))
    channels = int(root.findtext("./RecordingInformation/NumberOfChannels", ""))
    duration = float(root.findtext("./RecordingInformation/DurationSeconds", ""))
    if channels <= 0 or not math.isfinite(duration) or duration <= 0:
        raise ValueError("Invalid XML recording metadata")
    return Recording(root.findtext("./PatientInformation/ID", "").strip(), start, channels, duration)


def load_recordings(paths, reader):
    records, invalid = {}, set()
    for path in paths:
        try:
            records[path] = reader(path)
        except (ValueError, ET.ParseError):
            invalid.add(path)
    return records, invalid


def same_signal(ecg, xml):
    return ecg.channels == xml.channels and abs(ecg.duration - xml.duration) <= 1


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.digest()


def truncated_id_match(ecg_path, ecg, xml_path, xml):
    filename_id = normalize_id(ecg_path.name)
    if not filename_id or filename_id != normalize_id(xml_path.name):
        return False
    full_id = xml.raw_id.encode("cp1255", errors="replace")
    return len(full_id) > 19 and len(ecg.id_bytes) == 19 and full_id[:19] == ecg.id_bytes


def filename_has_date(path, date):
    return any(
        re.search(r"(?<!\d)" + re.escape(token) + r"(?!\d)", path.stem)
        for token in (date.isoformat(), *(
            f"{day}.{month}.{year}"
            for day in {str(date.day), f"{date.day:02d}"}
            for month in {str(date.month), f"{date.month:02d}"}
            for year in (str(date.year), f"{date.year % 100:02d}")
        ))
    )


def relative(path):
    return path.relative_to(ROOT).as_posix() if path else ""


def dataset_rows(dataset, aliases):
    base = RAW / dataset
    ecg_paths = sorted(base.rglob("*.ecg"))
    xml_paths = sorted(base.rglob("*.xml"))
    if not ecg_paths or not xml_paths:
        raise SystemExit(f"Missing ECG or XML files under {base}")
    ecgs, invalid_ecgs = load_recordings(ecg_paths, read_ecg)
    xmls, invalid_xmls = load_recordings(xml_paths, read_xml)
    rows = []
    used_xmls = set()

    def canonical(record):
        return aliases.get(record.patient_id, record.patient_id)

    def add(ecg_path, xml_path, status, reason, candidates=()):
        ecg, xml = ecgs.get(ecg_path), xmls.get(xml_path)
        rows.append(dict(
            dataset=dataset, ecg_path=relative(ecg_path), xml_path=relative(xml_path),
            canonical_patient_id=next((canonical(r) for r in (ecg, xml) if r and canonical(r)), "")
            or (normalize_id(ecg_path.name) if ecg_path and xml_path else ""),
            ecg_patient_id=ecg.raw_id if ecg else "", xml_patient_id=xml.raw_id if xml else "",
            ecg_date=ecg.start.date().isoformat() if ecg else "",
            xml_date=xml.start.date().isoformat() if xml else "",
            status=status, confidence={"PAIRED": "HIGH", "PROBABLE": "MEDIUM"}.get(status, "NONE"),
            reason=reason, ecg_bytes=ecg_path.stat().st_size if ecg_path else "",
            xml_bytes=xml_path.stat().st_size if xml_path else "",
            candidate_paths=" | ".join(relative(path) for path in sorted(candidates)),
            ecg_start=ecg.start.isoformat() if ecg else "", xml_start=xml.start.isoformat() if xml else "",
        ))
        if xml_path:
            used_xmls.add(xml_path)

    # Match on the full start time. IDs must independently identify both files.
    xml_by_start = defaultdict(list)
    ecg_by_start = defaultdict(list)
    for path, xml in xmls.items():
        xml_by_start[xml.start].append(path)
    for path, ecg in ecgs.items():
        ecg_by_start[ecg.start].append(path)

    duplicates = {}
    for paths in ecg_by_start.values():
        by_size = defaultdict(list)
        for path in paths:
            by_size[path.stat().st_size].append(path)
        for same_size in by_size.values():
            if len(same_size) < 2:
                continue
            first_by_hash = {}
            for path in same_size:
                digest = sha256(path)
                first = first_by_hash.setdefault(digest, path)
                if path != first:
                    duplicates[path] = first

    exact = {}
    contenders = defaultdict(list)
    for path, ecg in ecgs.items():
        if path in duplicates:
            continue
        candidates = [
            other for other in xml_by_start[ecg.start]
            if canonical(ecg) and canonical(ecg) == canonical(xmls[other])
        ]
        exact[path] = candidates
        for other in candidates:
            contenders[other].append(path)

    # Consider truncation only when both sides are free of exact-ID candidates.
    truncated = {}
    for path, candidates in exact.items():
        if candidates:
            continue
        ecg = ecgs[path]
        matches = [
            other for other in xml_by_start[ecg.start]
            if not contenders[other] and same_signal(ecg, xmls[other])
            and truncated_id_match(path, ecg, other, xmls[other])
        ]
        truncated[path] = matches
    for path, matches in truncated.items():
        for other in matches:
            contenders[other].append(path)

    for path in ecg_paths:
        if path in invalid_ecgs:
            add(path, None, "INVALID_ECG", "invalid ISHNE header or recording metadata")
            continue
        if path in duplicates:
            add(path, None, "DUPLICATE_ECG", "byte-identical ECG excluded", [duplicates[path]])
            continue
        ecg = ecgs[path]
        candidates = exact[path] or truncated.get(path, [])
        if len(candidates) == 1 and len(contenders[candidates[0]]) == 1:
            other = candidates[0]
            xml = xmls[other]
            if not same_signal(ecg, xml):
                add(path, None, "METADATA_CONFLICT", "channel count or duration differs", candidates)
            elif not exact[path]:
                add(path, other, "PROBABLE", "ECG ID is a truncated XML ID; filename IDs and signal metadata agree")
            elif ecg.patient_id != xml.patient_id:
                add(path, other, "PROBABLE", "configured ID alias; start time and signal metadata agree")
            else:
                add(path, other, "PAIRED", "embedded patient ID, exact start time, channels and duration agree")
        elif candidates:
            add(path, None, "AMBIGUOUS", "multiple ECG or XML candidates", candidates)
        else:
            corrupt = [
                other for other in invalid_xmls
                if canonical(ecg) and canonical(ecg) == normalize_id(other.name)
                and filename_has_date(other, ecg.start.date())
            ]
            if corrupt:
                add(path, None, "CORRUPTED_XML", "same-patient/date filename candidates are invalid XML", corrupt)
            else:
                add(path, None, "MISSING_XML", "no verified XML export", xml_by_start[ecg.start])

    for path in xml_paths:
        if path in used_xmls:
            continue
        if path in invalid_xmls:
            add(None, path, "CORRUPTED_XML", "XML is empty, invalid or lacks recording metadata")
        elif contenders[path]:
            status = "AMBIGUOUS" if len(contenders[path]) > 1 or any(
                len(exact[ecg] or truncated.get(ecg, [])) > 1 for ecg in contenders[path]
            ) else "METADATA_CONFLICT"
            add(None, path, status, "candidate ECG could not be verified", contenders[path])
        else:
            add(None, path, "MISSING_ECG", "no verified ECG recording")
    return rows


def main():
    parser = argparse.ArgumentParser(description="Build the local ECG/XML pairing manifest.")
    parser.add_argument("--output", type=Path, default=OUT)
    parser.add_argument("--alias", action="append", default=[], metavar="OLD=NEW",
                        help="Optional patient ID correction, classified as probable. Repeat as needed.")
    args = parser.parse_args()
    aliases = {}
    for alias in args.alias:
        old, separator, new = alias.partition("=")
        if not separator or "=" in new or not normalize_id(old) or not normalize_id(new):
            parser.error("--alias requires OLD=NEW with valid patient IDs")
        aliases[normalize_id(old)] = normalize_id(new)

    rows = [row for dataset in DATASETS for row in dataset_rows(dataset, aliases)]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", newline="", encoding="utf-8", dir=args.output.parent, delete=False
        ) as handle:
            temporary = Path(handle.name)
            writer = csv.DictWriter(handle, fieldnames=FIELDS)
            writer.writeheader()
            for index, row in enumerate(rows, 1):
                writer.writerow(dict(row, pair_id=f"{row['dataset']}_{index:06d}"))
        temporary.replace(args.output)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    print(f"Wrote {len(rows)} manifest rows to {args.output}")


if __name__ == "__main__":
    main()
