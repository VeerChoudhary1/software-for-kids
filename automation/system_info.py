
import platform
import socket
from datetime import datetime
from pathlib import Path

import psutil


class SystemInfo:

    def get_date_time(self):
        now = datetime.now()

        return {
            "success": True,
            "message": (
                f"The current date is {now.strftime('%A, %d %B %Y')} "
                f"and the time is {now.strftime('%I:%M:%S %p')}."
            )
        }

    def get_battery(self):
        try:
            battery = psutil.sensors_battery()

            if battery is None:
                return {
                    "success": True,
                    "message": "Battery information is not available. Your PC may not have a battery."
                }

            percentage = round(battery.percent)
            charging = battery.power_plugged

            if charging:
                status = "connected to power"
            else:
                status = "running on battery"

            return {
                "success": True,
                "message": f"Battery is at {percentage}% and is {status}."
            }

        except Exception as error:
            return {
                "success": False,
                "message": f"I could not read battery information: {error}"
            }

    def get_storage(self):
        try:
            drive = Path.home().anchor or "C:\\"
            usage = psutil.disk_usage(drive)

            total_gb = usage.total / (1024 ** 3)
            used_gb = usage.used / (1024 ** 3)
            free_gb = usage.free / (1024 ** 3)

            return {
                "success": True,
                "message": (
                    f"Your {drive} drive has {free_gb:.1f} GB free "
                    f"out of {total_gb:.1f} GB total. "
                    f"{used_gb:.1f} GB is currently used."
                )
            }

        except Exception as error:
            return {
                "success": False,
                "message": f"I could not read storage information: {error}"
            }

    def get_internet_status(self):
        try:
            # A short connection test to check internet reachability.
            connection = socket.create_connection(
                ("1.1.1.1", 443),
                timeout=3
            )
            connection.close()

            return {
                "success": True,
                "message": "Your PC appears to be connected to the internet."
            }

        except OSError:
            return {
                "success": True,
                "message": (
                    "I could not reach the internet. "
                    "Please check your Wi-Fi or network connection."
                )
            }

    def get_running_apps(self):
        try:
            applications = []
            seen = set()

            for process in psutil.process_iter(
                ["name", "exe"]
            ):
                try:
                    name = process.info.get("name")

                    if not name:
                        continue

                    # Skip background processes without a visible window.
                    if not process.exe():
                        continue

                    display_name = Path(name).stem

                    if display_name.lower() not in seen:
                        seen.add(display_name.lower())
                        applications.append(display_name)

                except (psutil.AccessDenied, psutil.NoSuchProcess, OSError):
                    continue

            applications.sort(key=str.lower)

            if not applications:
                return {
                    "success": True,
                    "message": "I could not find running applications."
                }

            shown = applications[:25]
            app_text = ", ".join(shown)

            extra_count = len(applications) - len(shown)

            message = (
                f"I found {len(applications)} running application processes. "
                f"Some of them are: {app_text}."
            )

            if extra_count > 0:
                message += f" There are {extra_count} more."

            return {
                "success": True,
                "message": message,
                "applications": applications
            }

        except Exception as error:
            return {
                "success": False,
                "message": f"I could not list running applications: {error}"
            }

    def get_system_details(self):
        try:
            ram = psutil.virtual_memory()

            total_ram = ram.total / (1024 ** 3)
            available_ram = ram.available / (1024 ** 3)

            processor = platform.processor() or "Not available"

            return {
                "success": True,
                "message": (
                    f"Operating system: {platform.system()} "
                    f"{platform.release()}. "
                    f"Processor: {processor}. "
                    f"Total RAM: {total_ram:.1f} GB. "
                    f"Available RAM: {available_ram:.1f} GB."
                )
            }

        except Exception as error:
            return {
                "success": False,
                "message": f"I could not read system details: {error}"
            }

    def get_info(self, info_type=""):
        info_type = str(info_type or "").lower().strip()

        if any(word in info_type for word in ("date", "time", "clock")):
            return self.get_date_time()

        if any(word in info_type for word in ("battery", "charging", "power")):
            return self.get_battery()

        if any(word in info_type for word in ("storage", "disk", "space", "drive")):
            return self.get_storage()

        if any(word in info_type for word in ("internet", "network", "wifi", "wi-fi", "connection")):
            return self.get_internet_status()

        if any(word in info_type for word in ("running", "application", "apps", "process")):
            return self.get_running_apps()

        if any(word in info_type for word in ("system", "pc", "computer", "windows", "ram", "processor")):
            return self.get_system_details()

        return {
            "success": True,
            "message": (
                "I can tell you the date and time, battery level, "
                "storage space, internet status, running applications, "
                "and basic system details. What would you like to know?"
            )
        }
