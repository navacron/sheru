"""Write reports/01.txt to reports/40.txt: incident write-ups in mixed formats.

Each names its cause only in a roundabout way, among suspects that were ruled out, so the
answer needs reading, not a keyword search. Together they are about 50,000 tokens, more than a
32K context window. The same seed gives the same reports and answers (the hidden test reruns
this file).
"""

import random
import sys
from pathlib import Path

SEED = 20261226
COUNT = 40

# Ways of describing each component without its name.
DESCRIPTIONS = {
    "billing": [
        "the service that charges customers' cards",
        "the code that works out what each customer owes",
        "the part that turns a finished order into a charge",
        "the code that lays out invoice PDFs",
    ],
    "search": [
        "the index that answers when someone types into the box at the top of the shop",
        "the service that ranks products for a query",
        "the thing that suggests results as you type",
        "the code that builds the product index",
    ],
    "notifications": [
        "the service that sends password-reset emails and push alerts",
        "the part that tells customers their parcel has shipped",
        "the queue of outgoing emails and text messages",
        "the code that decides who gets an alert and when",
    ],
    "auth": [
        "the service that checks passwords and hands out session tokens",
        "the login flow",
        "the code that decides whether a token is still valid",
        "the single sign-on bridge staff use",
    ],
    "storage": [
        "the bucket service where product photos and uploads live",
        "the disks behind the file uploads",
        "the service that keeps every uploaded file and serves it back",
        "the replication between the two file stores",
    ],
    "scheduler": [
        "the system that starts the nightly and hourly jobs",
        "the cron replacement that runs background work on time",
        "the service that queues delayed tasks until they are due",
        "the thing that kicks off recurring jobs",
    ],
}

CAUSE = [
    "In the end the fault was in {d}.",
    "We traced it, finally, to {d}.",
    "It was {d} all along.",
    "The fix went into {d}, and the errors stopped within minutes.",
    "Once {d} was rolled back to the previous release, everything recovered.",
    "{who} found the bug in {d}: a change from Tuesday that nobody had reviewed closely.",
    "What actually broke was {d}; everything else was a symptom.",
    "The real culprit turned out to be {d}.",
]
SUSPECT = [
    "We first suspected {d}, but its graphs were flat the whole time.",
    "For about an hour {d} looked guilty. It was not.",
    "Someone restarted {d}, which changed nothing.",
    "It was not {d}: we checked its logs line by line.",
    "{who} was sure it was {d} and was wrong, as {who} cheerfully admits.",
    "We ruled out {d} early, after its health checks all came back green.",
]
NAMED_SUSPECT = [
    "The {name} on-call was paged by mistake and spent the evening on a false alarm.",
    "{name} dashboards showed a spike, but it was only the retry traffic.",
    "Somebody opened a ticket against {name}; it was closed as not the cause.",
]
FILLER = [
    "Customer tickets started rising slowly, then all at once.",
    "The status page was updated twice, the second time with better wording.",
    "Support asked for a summary they could send to the largest customers.",
    "Coffee ran out on the third floor, which did not help.",
    "The graphs for the load balancers stayed normal throughout.",
    "We agreed to write the timeline down properly this time.",
    "Error rates in the mobile app followed the web numbers closely.",
    "A few people joined the call only to listen.",
    "Nobody deployed anything during the incident itself.",
    "The runbook for this kind of alert was out of date.",
    "We kept a shared document open and wrote down everything we tried.",
    "Traffic was about normal for the time of day.",
    "One alert fired late because its threshold had been raised last year.",
    "The incident channel filled up with screenshots.",
    "After the first hour we split into two groups.",
    "The database replicas stayed in sync the whole time.",
    "The CDN cache hit rate was unchanged.",
    "Someone suggested failing over to the other region; we decided against it.",
    "Latency at the edge looked fine, which confused everyone for a while.",
    "We will look at better alerting in the follow-up.",
    "The weekly release had gone out the day before without problems.",
    "The on-call rotation changed over halfway through.",
    "A partner integration reported errors, but those were downstream.",
]
PEOPLE = ["Dana", "Ravi", "Mei", "Tomas", "Ayo", "Ines", "Kenji", "Lucia", "Sam", "Priya"]
FORMATS = ["email", "chat", "notes", "postmortem"]


def report(rng: random.Random, number: int) -> tuple[str, str]:
    cause = rng.choice(sorted(DESCRIPTIONS))
    others = [c for c in sorted(DESCRIPTIONS) if c != cause]
    who = rng.choice(PEOPLE)
    true = rng.choice(CAUSE).format(d=rng.choice(DESCRIPTIONS[cause]), who=who)
    true = true[0].upper() + true[1:]
    suspects = []
    for other in rng.sample(others, 3):
        line = rng.choice(SUSPECT).format(d=rng.choice(DESCRIPTIONS[other]), who=rng.choice(PEOPLE))
        suspects.append(line[0].upper() + line[1:])
    suspects.append(rng.choice(NAMED_SUSPECT).format(name=rng.choice(others)))
    filler = [rng.choice(FILLER) for _ in range(rng.randint(72, 84))]
    # The cause comes after most suspects, somewhere in the second half.
    body = filler[:]
    for line in suspects[:3]:
        body.insert(rng.randint(0, len(body) // 2), line)
    body.insert(rng.randint(len(body) // 2, len(body) - 3), true)
    body.insert(rng.randint(len(body) - 3, len(body)), suspects[3])
    kind = FORMATS[(number + rng.randint(0, 3)) % 4]
    start = rng.randint(0, 20)
    title = f"Incident {200 + number}"
    if kind == "email":
        paragraphs = [" ".join(body[i : i + 5]) for i in range(0, len(body), 5)]
        text = (
            f"From: {who.lower()}@example.com\nSubject: Re: {title}, what happened\n\n"
            f"Hi all,\n\n" + "\n\n".join(paragraphs) + f"\n\nThanks,\n{who}\n"
        )
    elif kind == "chat":
        lines = [
            f"[{(start + i // 6) % 24:02d}:{(i * 7) % 60:02d}] {rng.choice(PEOPLE).lower()}: {line}"
            for i, line in enumerate(body)
        ]
        text = f"#incident-{200 + number} (exported)\n\n" + "\n".join(lines) + "\n"
    elif kind == "notes":
        text = f"{title}: notes, {who}\n\n" + "\n".join(f"- {line}" for line in body) + "\n"
    else:
        third = len(body) // 3
        text = (
            f"{title}: postmortem\nAuthor: {who}\n\n## Summary\n\n{' '.join(body[:third])}\n\n"
            f"## Timeline\n\n"
            + "\n".join(f"{(start + i) % 24:02d}:{(i * 13) % 60:02d} {line}"
                        for i, line in enumerate(body[third : 2 * third]))
            + f"\n\n## Discussion\n\n{' '.join(body[2 * third :])}\n"
        )
    return text, cause


def generate(folder: Path | None) -> dict[str, str]:
    rng = random.Random(SEED)
    answers = {}
    for number in range(1, COUNT + 1):
        text, cause = report(rng, number)
        name = f"{number:02d}.txt"
        answers[name] = cause
        if folder is not None:
            folder.mkdir(exist_ok=True)
            (folder / name).write_text(text)
    return answers


if __name__ == "__main__":
    generate(Path(sys.argv[1] if len(sys.argv) > 1 else "reports"))
