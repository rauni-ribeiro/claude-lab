import time
import os

def clear():
    os.system('cls' if os.name == 'nt' else 'clear')

ben = r"""
          ___________
         |___________|
         |           |
         |___________|
        /             \
       ░░░░░░░░░░░░░░░░░
      ░░░░░░░░░░░░░░░░░░░
      ░░                ░░
      ░░  O╗   ░░  ░░   ░░
      ░░  ╚╝   ░░  ░░   ░░
      ░░    \  ░░░░░░   ░░
      ░░     ~______~   ░░
      ░░░░░░░░░░░░░░░░░░░░
       ░░░░░░░░░░░░░░░░░░
        ▓▓▓▓▓▓▓▓▓▓▓▓▓▓
       ▓▓  ░░░░░░░░  ▓▓
       ▓▓  ░░░░░░░░  ▓▓
        ▓▓▓▓▓▓▓▓▓▓▓▓▓
          ▓▓       ▓▓
          ██       ██
          ██       ██
        ██████   ██████
"""


header = """
╔══════════════════════════════════╗
║         B E N  v1.0              ║
║    FinOps & Tech Counselor       ║
║  "With great power comes great   ║
║       cost optimization."        ║
╚══════════════════════════════════╝
"""

footer = """
  > INITIALIZING BEN...
  > LOADING BRUTALLY HONEST MODULE...
  > MONOCLE CALIBRATED...
  > READY TO EVALUATE YOUR PROJECT.
"""

def typewrite(text, delay=0.03):
    for char in text:
        print(char, end='', flush=True)
        time.sleep(delay)

clear()
print(header)
print(ben)
typewrite(footer)
print()