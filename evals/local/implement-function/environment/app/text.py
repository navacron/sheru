def slugify(title):
    """Turn a title into a URL slug.

    - Lowercase ASCII letters and digits are kept; letters are lowercased.
    - Accented letters lose their accents: "Café" becomes "cafe".
    - Every run of other characters becomes a single "-".
    - There is no "-" at the start or end.

    slugify("Hello, World!") == "hello-world"
    """
    raise NotImplementedError
