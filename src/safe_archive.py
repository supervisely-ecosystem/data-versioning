"""Extract dataset archives without trusting their paths, links or metadata."""

import copy
import logging
import ntpath
import os
import shutil
import tarfile
from pathlib import PureWindowsPath

_LOG = logging.getLogger(__name__)


def _inside(root, path):
    resolved = os.path.realpath(path)
    if os.path.commonpath((root, resolved)) != root:
        raise shutil.ReadError(f"Archive path is outside the destination: {path!r}")
    return resolved


def _relative_path(name):
    parts = name.split("/")
    if not name or name.startswith("/") or ".." in parts:
        raise shutil.ReadError(f"Unsafe archive path: {name!r}")
    if os.name == "nt" and (
        "\\" in name
        or ntpath.splitdrive(name)[0]
        or any(
            part not in {"", ".", ".."}
            and (part.endswith((".", " ")) or ":" in part or PureWindowsPath(part).is_reserved())
            for part in parts
        )
    ):
        raise shutil.ReadError(f"Unsafe archive path: {name!r}")
    return name


def _destination(target_dir):
    target_dir = os.path.normpath(target_dir)
    if os.path.islink(target_dir):
        raise shutil.ReadError(f"Archive destination is a symbolic link: {target_dir!r}")
    return os.path.realpath(target_dir)


def extract_snapshot_tar(archive, target_dir):
    root = _destination(target_dir)
    data_filter = getattr(tarfile, "data_filter", None)

    def checked(member, destination):
        try:
            return checked_member(member, destination)
        except (shutil.ReadError, OSError, ValueError) as error:
            _LOG.warning("Skipping tar member %r: %s", member.name, error)
            return None

    def checked_member(member, destination):
        path = os.path.join(destination, _relative_path(member.name.lstrip("/")))
        _inside(root, path)
        if member.name.startswith("/"):
            _LOG.warning("Extracting absolute tar member %r as a relative path", member.name)
            member = copy.copy(member)
            member.name = member.name.lstrip("/")
        if not (member.isreg() or member.isdir()):
            raise shutil.ReadError(f"Unsupported snapshot member: {member.name!r}")
        if data_filter is not None:
            try:
                return data_filter(member, destination)
            except tarfile.FilterError as error:
                raise shutil.ReadError(str(error)) from error
        # Python builds before PEP 706 was backported still need per-member
        # validation and must not apply archive-controlled modes or ownership.
        member = copy.copy(member)
        member.uid = member.gid = -1
        member.uname = member.gname = ""
        member.mode = 0o755 if member.isdir() else 0o600 | (member.mode & 0o100)
        return member

    if data_filter is not None:
        archive.extractall(root, filter=checked)
    else:
        def safe_members():
            for member in archive:
                member = checked(member, root)
                if member is not None:
                    yield member

        archive.extractall(root, members=safe_members())
