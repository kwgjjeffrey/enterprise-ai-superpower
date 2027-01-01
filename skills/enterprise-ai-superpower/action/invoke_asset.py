"""Invoke an authorized page, function or table through the registered runtime."""
import argparse
import json
import os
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


def preload_params(parser, args):
    """Copy fields as data. Only the reviewed argv chooses the operation and keys."""
    params = args.params.copy()

    def load(name):
        try:
            return json.loads(os.environ[name])
        except (KeyError, ValueError, RecursionError):
            parser.error(f'{name} is missing or invalid.')

    def add(key, value):
        if not key.strip() or key in params:
            parser.error('Supply each named parameter only once.')
        params[key] = value

    if args.event_param:
        event = load('EA_EVENT_JSON')
        for key, field in args.event_param:
            if not isinstance(event, dict) or field not in event:
                parser.error('The event does not contain the requested field.')
            add(key, event[field])
    if args.handoff_param:
        inputs = load('EA_INPUTS_JSON')
        for key, index in args.handoff_param:
            if (not isinstance(inputs, list) or not index.isascii() or not index.isdecimal()
                    or len(index) > 8 or int(index) >= len(inputs) or not isinstance(inputs[int(index)], str)):
                parser.error('Choose an available handoff by its zero-based index.')
            add(key, inputs[int(index)])
    return params


def parse_request(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path', help='Capability path from search or view.')
    parser.add_argument('--params', type=json.loads, default={}, help='JSON object. Omit to read the bound page or call a zero-argument function.')
    parser.add_argument('--instance', help='Standalone runner instance for this page.')
    parser.add_argument('--event-param', nargs=2, action='append', metavar=('NAME', 'FIELD'),
                        help='Pass one field of the current event as a parameter.')
    parser.add_argument('--handoff-param', nargs=2, action='append', metavar=('NAME', 'INDEX'),
                        help='Pass one required handoff as a parameter, starting at 0.')
    args = parser.parse_args(argv)
    if not isinstance(args.params, dict):
        parser.error('--params must be a JSON object')
    return operation(args.path, preload_params(parser, args), args.instance)


if __name__ == '__main__':
    raise SystemExit(display(parse_request(), output='invocation'))
