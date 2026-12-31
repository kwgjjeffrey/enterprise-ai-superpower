"""Invoke an authorized page, function or table through the registered runtime."""
import argparse
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from utils.runtime_client import display, request


def operation(asset_path, params=None, instance_id=None):
    if params is not None and not isinstance(params, dict):
        raise ValueError('Supply params as a JSON object.')
    action = {'operation': 'action.invoke', 'asset_path': asset_path, 'params': params if params is not None else {}}
    if instance_id:
        action['instance_id'] = instance_id
    return action


def invoke(asset_path, params=None, instance_id=None):
    result = request(operation(asset_path, params, instance_id))
    if result.get('ok') is False:
        return result
    return {'path': result['path'], 'data': result['data']}


def parse_request(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path', help='Capability path from search or view.')
    parser.add_argument('--params', type=json.loads, default={}, help='JSON object. Omit to read the bound page or call a zero-argument function.')
    parser.add_argument('--instance', help='Standalone runner instance for this page.')
    args = parser.parse_args(argv)
    if not isinstance(args.params, dict):
        parser.error('--params must be a JSON object')
    return operation(args.path, args.params, args.instance)


if __name__ == '__main__':
    raise SystemExit(display(parse_request(), output='invocation'))
