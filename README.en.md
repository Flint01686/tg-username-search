<p align="center">
  <strong>English</strong> · <a href="README.md">Русский</a>
</p>

# Telegram username check

The program opens Telegram Web and reads the username field in Edit Profile. That is the same answer a person sees in Settings.

The sign-in lives in a browser profile on this machine. The profile directory is not part of the project files: each run uses its own account and its own local profile.

The check does not press save. When it finishes, the field is put back to the previous username.

The compatible build is Telegram WebK 2.3 (687). That line sits at the bottom of Settings in the window the program opens. A different build stops the check before the username field is touched.

## Demonstration

https://github.com/user-attachments/assets/77d9ee5d-e6ff-44b4-8bc0-68933640495c

The recording is the Telegram Web step. Names are typed into the field one after another, and the label answers: available, already taken, for sale, or invalid. Save is not pressed.

The recording is the second step of a combined check. First the open pages on `t.me` and Fragment drop names that are already taken or already for sale. Those pages do not need an application token. An empty page does not mean the name is free: the field reads the names that remain, as in the recording.

The same field can be asked immediately, without the pages. `python check.py name` does that. In both cases the answer comes from the field.

## Install

Google Chrome has to be installed.

```text
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

On Linux and macOS the `python` command is the same; the path inside `.venv` is not.

## Sign in

Once on this machine:

```text
python check.py login
```

A Telegram Web window opens. Sign in with your own account. When the chat list appears, the profile is stored. The window language is English or Russian.

The default profile directory is `data/web-profile`. Another directory can be set in a local `.env`. That file is not part of the project:

```text
TG_WEB_PROFILE=
```

An empty value means the default directory.

## Check

```text
python check.py example
python check.py one two three
```

From code:

```python
from checker import Checker

with Checker() as names:
    print(names.check("example"))
```

`check` returns one word:

| Word | What the field said |
| --- | --- |
| `free` | the name can be taken |
| `taken` | already taken |
| `sale` | it can be bought |
| `reserved` | the shape is valid, but the field calls the name invalid |
| `invalid` | shorter than 5 characters or outside the character rule; the site is not asked |
| `unknown` | the field label was not recognized |

Several names are checked half a second apart. A different gap is `Checker(pause=1)`.
