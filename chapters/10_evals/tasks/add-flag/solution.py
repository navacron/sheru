from pathlib import Path

path = Path("greet.py")
text = path.read_text()
text = text.replace(
    'parser.add_argument("name")\n',
    'parser.add_argument("name")\nparser.add_argument("--shout", action="store_true")\n',
)
text = text.replace(
    'print(f"Hello, {args.name}!")',
    'greeting = f"Hello, {args.name}!"\nprint(greeting.upper() if args.shout else greeting)',
)
path.write_text(text)
