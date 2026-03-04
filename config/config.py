"""
Configuration — loads DB credentials from parent .env and reads all parameter files.
"""

import os
import json
from dotenv import load_dotenv

# .env lives one level up from my_result2 (ProtoMarketMaker root)
_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(_root, "..", ".env"))

db_params = {
    "host": os.getenv("HOST"),
    "port": os.getenv("PORT"),
    "database": os.getenv("DATABASE"),
    "user": os.getenv("USER_DB"),
    "password": os.getenv("PASSWORD"),
}

_param_dir = os.path.join(_root, "parameter")

with open(os.path.join(_param_dir, "config.json"), "r", encoding="utf-8") as f:
    CONFIG = json.load(f)

with open(os.path.join(_param_dir, "optimization_parameter.json"), "r", encoding="utf-8") as f:
    OPTIMIZATION_CONFIG = json.load(f)

with open(os.path.join(_param_dir, "optimized_parameter.json"), "r", encoding="utf-8") as f:
    BEST_CONFIG = json.load(f)
