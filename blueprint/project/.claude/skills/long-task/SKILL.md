---
name: long-task
description: Starts a long change in small steps, each in a fresh session, from a request file.
disable-model-invocation: true
---
The user wants the request in the file `$ARGUMENTS` done with the step script.

1. Read the file. List every rule that can be read in two ways and every name, text or limit that is missing. If there is one, stop and ask.
2. Check with `git status` that everything is committed. If not, stop and say so.
3. Print this command for the user and stop. Do not run it yourself: it takes an hour or more, and needs a terminal of its own.

   long-task.sh $ARGUMENTS --allowedTools "Bash(python3:*)" "Bash(git diff:*)" "Bash(git status:*)"
