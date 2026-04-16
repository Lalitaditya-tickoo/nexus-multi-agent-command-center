"""
System tools for NEXUS.
Time, date, system status - no external calls.
"""
from datetime import datetime
import platform
import os


def register(mcp):
    @mcp.tool()
    def get_current_time(timezone: str = "local") -> str:
        """
        Get current date and time.

        Args:
            timezone: 'local' for system time, or IANA timezone like 'Asia/Kolkata', 'US/Pacific'

        Returns:
            Current time and date formatted nicely
        """
        try:
            if timezone == "local":
                now = datetime.now()
                tz_name = "Local Time"
            else:
                from zoneinfo import ZoneInfo
                now = datetime.now(ZoneInfo(timezone))
                tz_name = timezone

            return f"""CURRENT TIME

{now.strftime('%A, %B %d, %Y')}
{now.strftime('%I:%M:%S %p')} ({tz_name})"""

        except Exception as e:
            return f"Error getting time: {str(e)}"

    @mcp.tool()
    def get_system_info() -> str:
        """
        Get information about the system NEXUS is running on.

        Returns:
            System details: OS, Python version, machine name
        """
        return f"""SYSTEM STATUS

OS: {platform.system()} {platform.release()}
Machine: {platform.node()}
Python: {platform.python_version()}
Processor: {platform.processor() or 'Unknown'}
CPU Cores: {os.cpu_count()}"""

    @mcp.tool()
    def get_greeting() -> str:
        """
        Get a time-appropriate greeting for the boss.

        Returns:
            Greeting based on time of day
        """
        hour = datetime.now().hour
        if 5 <= hour < 12:
            greeting = "Good morning"
        elif 12 <= hour < 17:
            greeting = "Good afternoon"
        elif 17 <= hour < 21:
            greeting = "Good evening"
        else:
            greeting = "Working late tonight"

        return f"{greeting}, boss. NEXUS online and ready."
