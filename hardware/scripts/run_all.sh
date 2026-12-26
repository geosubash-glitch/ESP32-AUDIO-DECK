#!/bin/sh
# Rebuild the FR4 Deck board from the netlist: place, route, finish, check, export.
set -e
cd "$(dirname "$0")"
/usr/bin/python3 build_board.py
/usr/bin/python3 route.py
/usr/bin/python3 finish_route.py --stitch
/usr/bin/python3 fab.py
/usr/bin/python3 mech_model.py
