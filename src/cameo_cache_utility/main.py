import getpass
import os
import shutil
import zipfile
from datetime import datetime
from enum import StrEnum
from pathlib import Path
from uuid import uuid4

import questionary


class CameoType(StrEnum):
    CSM = "cameo.systems.modeler"
    EA = "cameoea"
    MD = "magicdraw"


class CameoVersion(StrEnum):
    TWENTY_ONE = "2021x"
    TWENTY_TWO = "2022x"


class Operations(StrEnum):
    OFFLINE = "Remove Offline Projects"
    CACHE = "Remove Local Cache"


class CameoApplication:
    def __init__(self, username: str, cameo_type: str, cameo_version: str):
        self.username = username
        self.cameo_type = cameo_type
        self.cameo_version = cameo_version

        if not cameo_type or not cameo_version:
            raise ValueError("Cameo type and version must be specified.")
        self.offlinePath: str = self._build_offline_path()
        self.cachePath: str = self._build_cache_path()

    def _build_offline_path(self) -> str:
        return (
            Path("C:/Users")
            / self.username
            / "AppData"
            / "Local"
            / self.cameo_type
            / self.cameo_version
            / "restricted"
            / "offline"
        )

    def _build_cache_path(self) -> str:
        return (
            Path("C:/Users")
            / self.username
            / "AppData"
            / "Local"
            / self.cameo_type
            / self.cameo_version
        )

    def _check_for_path(self, path: str) -> bool:
        return Path(path).exists()

    def _create_archive(self, source: Path, target: Path) -> Path:
        archive = Path(shutil.make_archive(str(target), "zip", str(source)))

        if not archive.is_file() or archive.stat().st_size == 0:
            raise RuntimeError("Archive creation failed.")

        try:
            with zipfile.ZipFile(archive, "r") as zip_file:
                bad_file = zip_file.testzip()
        except zipfile.BadZipFile as error:
            raise RuntimeError("Archive verification failed.") from error

        if bad_file is not None:
            raise RuntimeError(f"Archive verification failed for file: {bad_file}")

        return archive

    def _create_unique_id(self) -> str:
        return str(uuid4()).split("-")[0]

    def _archive_directory(self) -> Path:
        return Path(self.cachePath).parent / "archives"

    def remove_offline_files(self, operation: Operations):
        iso_timestamp = datetime.now().strftime("%Y-%m-%dT%H-%M-%S")

        if operation == Operations.OFFLINE:
            path = self.offlinePath
            archive_label = "offline-projects"
        elif operation == Operations.CACHE:
            path = self.cachePath
            archive_label = "local-cache"
        else:
            raise ValueError("Invalid operation specified.")

        if not self._check_for_path(path):
            print(f"{archive_label} path could not be found.")
            return

        archive_directory = self._archive_directory()
        archive_directory.mkdir(parents=True, exist_ok=True)

        archive_name = f"{archive_label}-{iso_timestamp}-{self._create_unique_id()}"
        archive_path = archive_directory / archive_name

        try:
            print("Creating archive...")
            archive = self._create_archive(Path(path), archive_path)
        except (OSError, RuntimeError, shutil.Error) as error:
            print(f"Failed to create archive: {error}\nNo files will be removed.")
            return

        shutil.rmtree(Path(path))
        print(f"Original files removed.\nArchive saved to: {archive}")


def get_user_id():
    return getpass.getuser()


def clean_screen():
    if os.name == "nt":
        os.system("cls")
    else:
        os.system("clear")


def select_version():
    selection = questionary.select(
        "Select Cameo Version:",
        choices=[version.value for version in CameoVersion],
    ).ask()
    return selection


def select_application():
    selection = questionary.select(
        "Select Cameo Application:",
        choices=[app.value for app in CameoType],
    ).ask()
    return selection


def select_operations() -> list[str]:
    selection = questionary.checkbox(
        "Select Operations:",
        choices=[op.value for op in Operations],
    ).ask()
    print(f"Selected operations: {(', '.join(selection))}")
    return selection


def main():
    operations = select_operations()

    if operations is None:
        print("No operations selected.")
        return

    c = CameoApplication(
        username=get_user_id(),
        cameo_type=select_application(),
        cameo_version=select_version(),
    )

    if Operations.OFFLINE.value in operations:
        print(f"Offline Path: {c.offlinePath}")
    if Operations.CACHE.value in operations:
        print(f"Cache Path: {c.cachePath}")

    for op in operations:
        c.remove_offline_files(op)


if __name__ == "__main__":
    main()
