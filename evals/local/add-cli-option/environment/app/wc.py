import argparse

from textstats import count_words


def main():
    parser = argparse.ArgumentParser(description="Count words in a file")
    parser.add_argument("path")
    args = parser.parse_args()
    with open(args.path) as file:
        print(count_words(file.read()))


if __name__ == "__main__":
    main()
