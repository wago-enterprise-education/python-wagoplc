"""wagoplc.read_config

Read the configuration file.

Functions:

- read_config: read and validate the configuration
- validate_task: validate schema of tasks section to
ensure all parameters are present.
"""

from __future__ import annotations

import importlib
import logging
import os
import sys

import yaml
from schema import And, Or, Regex, Schema, SchemaError

from wagoplc.cc100 import CC100_9301, CC100_9401, CC100_9403
from wagoplc.constants import INPUT, LOG_FILE, OUTPUT, YAML_CONFIG
from wagoplc.controller import (
    AI,
    AIO,
    AO,
    DI,
    DIO,
    DO,
    IO,
    NI,
    PT,
    Controller,
    IOHandler,
)
from wagoplc.exceptions import InvalidConfigError
from wagoplc.tasks import Task

logger = logging.getLogger(__name__)
logging.basicConfig(
    filename=LOG_FILE,
    format="%(levelname)s - %(asctime)s - %(name)s: %(message)s",
    level=logging.DEBUG
)

def get_controller(controller_id: str) -> Controller:
    """Get controller object by item number.
    
    controller_id: item number
    """
    model, version = controller_id.split("-")
    model = int(model)
    version = int(version)
    
    if model == 751:
        if version == 9301:
            plc_obj = CC100_9301()
        elif version == 9401:
            plc_obj = CC100_9401()
        elif version == 9403:
            plc_obj = CC100_9403()
        plc_obj.init_fds()
    # Inform runtime of controller item number
    with open(".controller-id.txt", "w") as f:
        f.write(controller_id)

    return plc_obj

def read_config(task: Task | None = None, **script_vars) -> tuple[list[Task], IOHandler, Controller]:
    """Read the configuration file.
    
    :param task: Optional Task object from the application script
    :param script_vars: Variables defined in the script as keyword arguments
    :return: A list tasks, an IOHandler instance and a Controller instance.
    :raise FileNotFoundError: If the configuration file does not exist.
    :raise exceptions.InvalidConfigError: if the configuration does not include the itemNumber field, a function block or a task entry point do not exist, or if there are duplicates in the variable mapping.
    """
    if not os.path.exists(YAML_CONFIG):
        raise FileNotFoundError("'controller.yaml' does not exist.")
    with open(YAML_CONFIG, "r") as f:
        config = yaml.safe_load(f)
    if "itemNumber" not in config:
        raise InvalidConfigError("The field 'itemNumber' is missing.")
    item_number = config["itemNumber"]
    plc_obj = get_controller(item_number)
    logger.info(f"Using controller with item number '{item_number}'")
    
    # Get state variables
    var_mapping = {}
    if "vars" in config:
        # TODO: Validate schema
        for var in config["vars"]:
            if "fb" in var:
                # Variable is declared as a function block;
                # try to import it.
                try:
                    fb_import = var["fb"].split(".")
                    if len(fb_import) > 1:
                        # fb is in separate module
                        mod_name, func_name = fb_import
                    else:
                        # fb is likely in the standard library
                        mod_name, func_name = "wagoplc.fb", var["fb"]

                    fb_module = sys.modules.get(mod_name, importlib.import_module(mod_name))
                    fb = getattr(fb_module, func_name)
                    # Instantiate the function block
                    value = fb()
                except (ImportError, AttributeError):
                    raise InvalidConfigError(f"No such function block: '{var['fb']}'")
            else:
                # a plain variable with name and value
                value = var["value"]
            var_mapping[var["name"]] = value

    # Get I/O mapping
    if "io_mapping" in config:
        io_mapping = config["io_mapping"]
        for module, sections in io_mapping.items():
            for section_name, section in sections.items():
                if section_name in {"pii", "piq"}:
                    for id, var in section.items():
                        if var:
                            # Separate interface name from number
                            interface = "".join(g for g in id if g.isalpha()) 
                            index = int(id[len(interface):])
                            if interface == "di":
                                var_mapping[var] = DI(index, module)    
                            elif interface == "do":
                                var_mapping[var] = DO(index, module)
                            elif interface == "ai":
                                var_mapping[var] = AI(index, module)
                            elif interface == "ao":
                                var_mapping[var] = AO(index, module)
                            elif interface == "pt":
                                var_mapping[var] = PT(index, module)
                            elif interface == "ni":
                                var_mapping[var] = NI(index, module)
                            elif interface == "dio":
                                # Define type by section name
                                type = INPUT if section_name == "pii" else OUTPUT
                                var_mapping[var] = DIO(index, module, type)
                            elif interface == "aio":
                                type = INPUT if section_name == "pii" else OUTPUT
                                var_mapping[var] = AIO(index, module, type)

    # Script vars may overwrite config vars
    var_mapping.update(script_vars)
    # Catch duplicate I/O mappings
    values = list(var_mapping.values())
    duplicate_ios = {
        name: str(value) for name, value in var_mapping.items()
        if isinstance(value, IO) and values.count(value) > 1
    }
    if duplicate_ios:
        dups_sorted = dict(sorted(duplicate_ios.items(), key=lambda item: item[1]))
        raise InvalidConfigError(f"Duplicate I/O mappings in configuration: {dups_sorted}")

    iohandler = IOHandler(plc_obj, var_mapping)
    
    # Get task definitions
    tasks = []
    # Add script task
    if task is not None:
        iohandler.set_task_vars(task)
        tasks.append(task)
        logger.debug(f"Task '{task.name}' with script entry point '{task.cycle_func.__name__}' registered")

    if "tasks" in config:
        validate_task(config)
        # Filter out None values
        for task_config in config["tasks"]:
            # Filter out None values
            task_config = {k: v for k, v in task_config.items() if v is not None}
            entry: str = task_config["entry"]
            module_name, func_name = entry.rsplit(".")
            # Get task definitions from config and retrieve the task function
            try:
                module = importlib.import_module(module_name)
                task_config["entry"] = getattr(module, func_name)
                task = Task(**task_config)
                iohandler.set_task_vars(task)
                tasks.append(task)
                logger.debug(f"Task '{task.name}' with script entry point '{task.cycle_func.__name__}' registered")
            except (ModuleNotFoundError, AttributeError):
                raise InvalidConfigError(f"Function '{task_config['entry']}' for task '{task_config['name']}' not defined!")

    return tasks, iohandler, plc_obj

def validate_task(config) -> None:
    "Validate task schema."

    ENTRY_REGEX = r'^[A-Za-z_][A-Za-z0-9_]*\.[A-Za-z_][A-Za-z0-9_]*$'

    task_schema = {
        "name": And(str, len),
        "entry": And(str, Regex(ENTRY_REGEX)),
        "cycle_ms": Or(None, And(int, lambda x: 1 <= x <= 10000)),
        "priority": Or(None, And(int, lambda x: 1 <= x <= 15)),
        "watchdog_ms": Or(None, And(int, lambda x: 1 <= x <= 400000)),
        "sensitivity": Or(None, And(int, lambda x: 0 <= x <= 10)),
    }

    root_schema = Schema({
        "tasks": And(list, lambda lst: len(lst) >= 1, [task_schema])
    })

    try:
        root_schema.validate({"tasks": config["tasks"]})
    except SchemaError as e:
        raise InvalidConfigError(f"The given config is not valid.{e}")
