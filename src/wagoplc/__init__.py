"""
The wagoplc library.
"""

from __future__ import annotations

import sys

from wagoplc import read_config
from wagoplc.constants import SCRIPT_PATH
from wagoplc.controller import AI as AI
from wagoplc.controller import AIO as AIO
from wagoplc.controller import AO as AO

# All usable interfaces
from wagoplc.controller import DI as DI
from wagoplc.controller import DIO as DIO
from wagoplc.controller import DO as DO
from wagoplc.controller import NI as NI
from wagoplc.controller import PT as PT
from wagoplc.tasks import Scheduler, Task


def main(task: Task | None = None, **script_vars):
    """Main entry point to invoke the scheduler.

    tasks: a task given from the main script
    vars: variables given from the script as keyword arguments
    """
    sys.path.append(SCRIPT_PATH)
    tasks, iohandler, plc_obj = read_config.read_config(task, **script_vars)
    scheduler = Scheduler(tasks, iohandler, plc_obj)
    scheduler.run_tasks()