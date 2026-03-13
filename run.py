#!/usr/bin/env python3
"""
GeraltShop - The White Wolf's Emporium
A deliberately vulnerable web application set in the Witcher universe.
For educational and authorized security testing purposes only.
"""

from app import create_app

app = create_app()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
