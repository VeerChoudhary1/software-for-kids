
import os
import shutil
from pathlib import Path

from send2trash import send2trash


class FileManager:

    def __init__(self):
        self.home = Path.home()

        self.known_folders = {
            "desktop": self.home / "Desktop",
            "documents": self.home / "Documents",
            "downloads": self.home / "Downloads",
            "pictures": self.home / "Pictures",
            "music": self.home / "Music",
            "videos": self.home / "Videos",
        }

        # These locations must never be modified by EchoMind.
        self.protected_names = {
            "appdata",
            "windows",
            "program files",
            "program files (x86)",
            "programdata",
            "$recycle.bin",
            "system volume information",
        }

    def _result(self, success, message, **extra):
        return {
            "success": success,
            "message": message,
            **extra
        }

    def resolve_path(self, raw_path, default_to_documents=True):
        """Resolve a user-provided path safely."""

        if not raw_path or not str(raw_path).strip():
            raise ValueError("Please provide a file or folder path.")

        raw_path = os.path.expandvars(
            os.path.expanduser(str(raw_path).strip().strip('"'))
        )

        # Support paths such as Desktop\Homework.
        first_part = raw_path.replace("/", "\\").split("\\")[0].lower()

        if first_part in self.known_folders:
            base = self.known_folders[first_part]
            remaining = raw_path.replace("/", "\\").split("\\")[1:]
            candidate = base.joinpath(*remaining)

        else:
            candidate = Path(raw_path)

            if not candidate.is_absolute():
                if default_to_documents:
                    candidate = self.known_folders["documents"] / candidate
                else:
                    candidate = self.home / candidate

        resolved = candidate.resolve(strict=False)
        self._validate_path(resolved)

        return resolved

    def _validate_path(self, path):
        """Allow operations only inside the current user's home folder."""

        try:
            path.relative_to(self.home.resolve())
        except ValueError:
            raise PermissionError(
                "I can only manage files inside your user folder."
            )

        # Reject protected Windows and application folders.
        for part in path.parts:
            if part.lower() in self.protected_names:
                raise PermissionError(
                    "This is a protected system location."
                )

        if path == self.home.resolve():
            raise PermissionError(
                "I cannot modify your entire user folder."
            )

    
    def create_folder(self, folder_name, parent_path=""):
        print("CREATE_FOLDER FUNCTION CALLED")
        print("Folder name received:", repr(folder_name))
        print("Parent path received:", repr(parent_path))

        try:
            if not folder_name or not str(folder_name).strip():
                return self._result(False, "Please provide a folder name.")

            name = Path(str(folder_name).strip()).name

            if name in {"", ".", ".."}:
                return self._result(False, "That folder name is not valid.")

            parent = (
                self.resolve_path(parent_path)
                if parent_path
                else self.known_folders["documents"].resolve()
            )
            print("DOCUMENTS PATH:", self.known_folders["documents"].resolve())
            print("DESKTOP PATH:", self.known_folders["desktop"].resolve())
            print("SELECTED PARENT:", parent)

            parent.mkdir(parents=True, exist_ok=True)
            self._validate_path(parent)

            target = parent / name
            self._validate_path(target.resolve(strict=False))

            if target.exists():
                return self._result(False, "A file or folder with that name already exists.")

            target.mkdir()

            print("FOLDER ACTUALLY CREATED:", target.exists(), target)

            return self._result(
                True,
                f"Folder created successfully: {target}",
                path=str(target)
            )

        except Exception as error:
            print("FOLDER CREATION ERROR:", repr(error))
            return self._result(False, f"Could not create the folder: {error}")


    def create_file(self, file_name, parent_path=""):
        try:
            if not file_name or not str(file_name).strip():
                return self._result(False, "Please provide a file name.")

            name = Path(str(file_name).strip()).name

            if name in {"", ".", ".."}:
                return self._result(False, "That file name is not valid.")

            parent = (
                self.resolve_path(parent_path)
                if parent_path
                else self.known_folders["documents"].resolve()
            )

            parent.mkdir(parents=True, exist_ok=True)
            self._validate_path(parent)

            target = parent / name
            self._validate_path(target.resolve(strict=False))

            # Exclusive creation prevents accidental overwriting.
            with target.open("x", encoding="utf-8") as file:
                file.write("")

            return self._result(
                True,
                f"File created successfully: {target}",
                path=str(target)
            )

        except FileExistsError:
            return self._result(False, "A file with that name already exists.")
        except Exception as error:
            return self._result(False, f"Could not create the file: {error}")

    def delete_item(self, raw_path):
        """Send an item to the Windows Recycle Bin."""

        try:
            target = self.resolve_path(raw_path)

            if not target.exists():
                return self._result(False, "I could not find that file or folder.")

            if target.is_symlink():
                return self._result(False, "For safety, I cannot delete symbolic links.")

            if target == self.home.resolve():
                return self._result(False, "I cannot delete your user folder.")

            send2trash(str(target))

            return self._result(
                True,
                f"Moved to Recycle Bin: {target.name}"
            )

        except Exception as error:
            return self._result(False, f"Could not delete the item: {error}")

    def rename_item(self, raw_path, new_name):
        try:
            source = self.resolve_path(raw_path)

            if not source.exists():
                return self._result(False, "I could not find that file or folder.")

            if source.is_symlink():
                return self._result(False, "For safety, I cannot rename symbolic links.")

            new_name = str(new_name).strip()

            if not new_name or Path(new_name).name != new_name:
                return self._result(False, "Please provide a valid new name.")

            if new_name in {".", ".."}:
                return self._result(False, "That new name is not valid.")

            destination = source.with_name(new_name)
            self._validate_path(destination.resolve(strict=False))

            if destination.exists():
                return self._result(False, "An item with the new name already exists.")

            source.rename(destination)

            return self._result(
                True,
                f"Renamed successfully to: {new_name}",
                path=str(destination)
            )

        except Exception as error:
            return self._result(False, f"Could not rename the item: {error}")

    def move_item(self, raw_path, destination_path):
        try:
            source = self.resolve_path(raw_path)
            destination_folder = self.resolve_path(destination_path)

            if not source.exists():
                return self._result(False, "I could not find the item to move.")

            if source.is_symlink():
                return self._result(False, "For safety, I cannot move symbolic links.")

            if not destination_folder.exists() or not destination_folder.is_dir():
                return self._result(False, "The destination folder does not exist.")

            destination = destination_folder / source.name
            self._validate_path(destination.resolve(strict=False))

            if destination.exists():
                return self._result(False, "An item with that name already exists in the destination.")

            shutil.move(str(source), str(destination))

            return self._result(
                True,
                f"Moved successfully to: {destination}",
                path=str(destination)
            )

        except Exception as error:
            return self._result(False, f"Could not move the item: {error}")

    def copy_item(self, raw_path, destination_path):
        try:
            source = self.resolve_path(raw_path)
            destination_folder = self.resolve_path(destination_path)

            if not source.exists():
                return self._result(False, "I could not find the item to copy.")

            if source.is_symlink():
                return self._result(False, "For safety, I cannot copy symbolic links.")

            if not destination_folder.exists() or not destination_folder.is_dir():
                return self._result(False, "The destination folder does not exist.")

            destination = destination_folder / source.name
            self._validate_path(destination.resolve(strict=False))

            if destination.exists():
                return self._result(False, "An item with that name already exists in the destination.")

            if source.is_dir():
                shutil.copytree(source, destination)
            else:
                shutil.copy2(source, destination)

            return self._result(
                True,
                f"Copied successfully to: {destination}",
                path=str(destination)
            )

        except Exception as error:
            return self._result(False, f"Could not copy the item: {error}")

    def search_items(self, search_term, search_location=""):
        try:
            term = str(search_term).strip().lower()

            if not term:
                return self._result(False, "Please tell me what to search for.")

            if search_location:
                roots = [self.resolve_path(search_location)]
            else:
                roots = [
                    folder.resolve()
                    for folder in self.known_folders.values()
                    if folder.exists()
                ]

            results = []
            max_results = 50

            for root in roots:
                if not root.exists() or not root.is_dir():
                    continue

                for current_root, directories, files in os.walk(
                    root,
                    topdown=True,
                    followlinks=False
                ):
                    # Skip protected folders and symbolic-link directories.
                    directories[:] = [
                        name for name in directories
                        if name.lower() not in self.protected_names
                        and not (Path(current_root) / name).is_symlink()
                    ]

                    for name in directories + files:
                        if term in name.lower():
                            results.append(
                                str(Path(current_root) / name)
                            )

                            if len(results) >= max_results:
                                return self._result(
                                    True,
                                    f"I found {len(results)} matching items. Showing up to {max_results}.",
                                    results=results
                                )

            if not results:
                return self._result(
                    True,
                    "I could not find any matching files or folders.",
                    results=[]
                )

            return self._result(
                True,
                f"I found {len(results)} matching items.",
                results=results
            )

        except Exception as error:
            return self._result(False, f"Search failed: {error}", results=[])

    def open_item(self, raw_path):
        try:
            target = self.resolve_path(raw_path)

            if not target.exists():
                return self._result(False, "I could not find that file or folder.")

            os.startfile(str(target))

            return self._result(
                True,
                f"Opening: {target.name}"
            )

        except Exception as error:
            return self._result(False, f"Could not open the item: {error}")
