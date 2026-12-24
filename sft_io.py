"""Чтение / запись файлов .sft (Base64 + XML)."""

import os
import base64
import tempfile
import xml.etree.ElementTree as ET

from models import RegisteredSoftware

# .NET XmlSerializer пишет декларацию с encoding="utf-16", хотя байты внутри
# Base64 — UTF-8. Сохраняем этот формат для совместимости с эталонными файлами.
XML_DECLARATION = '<?xml version="1.0" encoding="utf-16"?>\r\n'


def decode_sft(filepath: str) -> list[RegisteredSoftware]:
    with open(filepath, "r", encoding="utf-8") as fh:
        raw = fh.read()
    try:
        xml_text = base64.b64decode(raw).decode("utf-8")
        root = ET.fromstring(xml_text)
    except Exception as exc:
        raise ValueError(
            "Файл повреждён или не является файлом .sft"
        ) from exc

    programs = []
    for elem in root.findall("RegisteredSoftware"):
        programs.append(
            RegisteredSoftware(
                id=_child_text(elem, "Id"),
                register_type=_child_text(elem, "RegisterType") or "Dictionary",
                software_type=_child_text(elem, "SoftwareType"),
                name=_child_text(elem, "Name"),
                version=_child_text(elem, "Version"),
                programming_language=_child_text(elem, "ProgrammingLanguage") or "",
            )
        )
    return programs


def encode_sft(programs: list[RegisteredSoftware], filepath: str) -> None:
    xml_text = _serialize_xml(programs)
    b64 = base64.b64encode(xml_text.encode("utf-8")).decode("ascii")

    target = os.path.abspath(os.path.expanduser(filepath))
    directory = os.path.dirname(target)

    if not os.path.isdir(directory):
        raise FileNotFoundError(f"Каталог не существует: {directory}")
    if os.path.isdir(target):
        raise IsADirectoryError(f"Путь указывает на каталог: {target}")

    # Пишем во временный файл и атомарно заменяем цель: старый файл
    # не теряется, если запись оборвётся на полпути.
    fd, tmp_path = tempfile.mkstemp(
        prefix=".sft-", suffix=".tmp", dir=directory
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(b64)
            fh.flush()
            os.fsync(fh.fileno())

        os.chmod(tmp_path, _target_mode(target))
        os.replace(tmp_path, target)
    except BaseException:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        raise


def _serialize_xml(programs: list[RegisteredSoftware]) -> str:
    root = ET.Element("ArrayOfRegisteredSoftware")
    root.set("xmlns:xsd", "http://www.w3.org/2001/XMLSchema")
    root.set("xmlns:xsi", "http://www.w3.org/2001/XMLSchema-instance")

    for prog in programs:
        elem = ET.SubElement(root, "RegisteredSoftware")
        _add_child(elem, "Id", prog.id)
        _add_child(elem, "RegisterType", prog.register_type)
        _add_child(elem, "SoftwareType", prog.software_type)
        _add_child(elem, "Name", prog.name)
        _add_child(elem, "Version", prog.version)
        _add_child(elem, "ProgrammingLanguage", prog.programming_language or "")

    ET.indent(root, space="  ")
    body = ET.tostring(root, encoding="unicode")
    body = body.replace("\r\n", "\n").replace("\n", "\r\n")
    return XML_DECLARATION + body


def _target_mode(target: str) -> int:
    """Права итогового файла: как у старого файла или по текущей umask."""
    if os.path.exists(target):
        return os.stat(target).st_mode & 0o777
    umask = os.umask(0)
    os.umask(umask)
    return 0o666 & ~umask


def _child_text(parent: ET.Element, tag: str) -> str:
    child = parent.find(tag)
    return (child.text or "") if child is not None else ""


def _add_child(parent: ET.Element, tag: str, text: str) -> ET.Element:
    elem = ET.SubElement(parent, tag)
    elem.text = text
    return elem
