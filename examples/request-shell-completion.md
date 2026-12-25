Add shell completion to Commander: `lib/`, `typings/`, tests, docs, changelog.

```js
program
  .completionCommand()
  .addOption(new Option('-f, --format <type>').choices(['json', 'yaml']))
  .command('deploy')
  .addArgument(new Argument('<branch>').completer((word, { options }) => branches(options.remote)));

program.complete(['deploy', '--format', 'j']);
// { candidates: [{ value: 'json', description: '' }], files: false, noSpace: false }
```

**Input**

1. `program.complete(words)`: `words` is what follows the program name; the last one, maybe `''`, is being completed (`[]` means `['']`). It returns an object as above, or a promise of it if a completer returned a promise. `files` says that file names fit too. `noSpace` is true if one of the candidates ends with `/`, `=` or `:`.
2. A candidate replaces the whole last word and must begin with it (case-sensitive). Each value appears once, the first wins. `description` is the first line of the description, or `''`.
3. The words before the last mean exactly what they mean for `parse()`: aliases, global options, default commands, positional and pass-through options, `--`, `--x=1`, grouped short flags, optional and variadic values, negative numbers. So does the last word, except that `-` and `--` begin an option wherever an option can stand.
4. `complete()` calls no `argParser`, action, hook or event listener, prints nothing and changes nothing (option values, `args`, later `parse()` calls).
5. The result is empty (no candidates, both flags false) after an unknown option or command, too many command-arguments, or a help or version option. Wrong values, missing required options and conflicts don't matter. With `allowUnknownOption()` an unknown option counts as a command-argument, as in `cmd.args`. After a stand-alone executable subcommand only `files` is true.

**Candidates**

6. Where a subcommand can stand: the visible ones with the text (summary or description) and in the order of the help, including the help command. A subcommand is offered by its name if that begins with the word, otherwise by each of its aliases that does. The help command takes the same list as its only argument, without itself.
7. Where a command-argument can stand: its values, after the subcommands. A command with a default command never uses its own arguments; instead, everything the default command offers at this place (subcommands, values, options) follows. Past the last argument there are no values, but still options.
8. The values of an argument or option come from its completer, otherwise its `choices()`, in their order. Without either, `files` is true. Values already typed for a variadic argument or option are left out.
9. `argument.completer(fn)` and `option.completer(fn)` are chainable. `fn(word, { command, args, options })` returns an array of strings or `{ value, description }`, `undefined` or `null` for file names, or a promise of these. If it throws or rejects, the result is empty.
   - `word`: the typed part of the value, without `--format=`.
   - `command`: the command that would run without the last word (maybe the default command), and `args` its command-arguments typed so far.
   - `options`: the typed options of this command and its ancestors, merged as in `optsWithGlobals()`, but raw: a string, an array for a variadic option, `true` for an option without a value, `false` for `--no-x`. No defaults or environment.
10. Where an option can stand and the word begins with `-`: the visible options of the command in the order of the help, with its help option, then those of its ancestors that `parse()` would accept there, nearest first, without their help options. An option is offered by its long flag if that begins with the word, otherwise by its short flag if that does.
11. Not offered are options already typed, also as the other one of `--x` and `--no-x`, unless they are variadic or have their own `argParser()` (`choices()` is none); and options in conflict with a typed one of the same command, whichever of the two called `conflicts()`.
12. After an option with a required value only its values are offered, even for a word with `-`. After one with an optional value or in a variadic list likewise, unless the word begins an option.
13. Values in the same word: `--format=j` gives `--format=json`, `-fj` gives `-fjson`, and `-vfj` gives `-vfjson` if `-v` takes no value. `--x=` for an option without a value and a group of only boolean flags give nothing.

**On the command line**

14. `program.completionCommand(enableOrName, description)`: no argument or `true` turns it on, `false` off, a string gives another name. It is off by default; the default name is `completion`, the description `print the script for shell completion`. `prog completion <shell>` prints the script for `bash` or `zsh`; a missing or other shell gives the usual errors. The help shows it as `completion <shell>` after the help command, `prog help completion` and `prog completion --help` show its own help, and `complete()` treats it like any subcommand. A subcommand of that name defined by the author wins.
15. While it is on and the very first argument is `__complete`, the rest are the words for `complete()`, whatever they look like. Output: a line `value<TAB>description` per candidate, without a description just the value (a tab in a description becomes a space); the last line is `:`, `:files`, `:noSpace` or `:files,noSpace`. Completers with promises need `parseAsync()`. `__complete` is shown nowhere.
16. Both write with `writeOut`, run no action or hook, do not check required options, then exit as `--version` does, with the code `commander.completion`.
17. All other command lines behave as without `completionCommand()`, also in a program without subcommands.

**Scripts**

18. bash: the script defines the function `_my_prog_completion` for a program `my-prog` (all but letters, digits and `_` becomes `_`), registers it with `complete -F`, calls the program by its name and needs no other package. Readline splits words at `=` and `:`; the script joins them again and removes from each candidate what stands up to the last `=` or `:` of the current word. Words after the cursor are not sent. Every value is one element of `COMPREPLY`, blanks escaped with a backslash. `files` adds the names from `compgen -f` for the current value, `noSpace` calls `compopt -o nospace`. If the program fails, `COMPREPLY` is empty and nothing is printed.
19. zsh: the first line is `#compdef my-prog`; descriptions are shown.
20. The types include `CompletionResult`, `CompletionCandidate` and `CompletionContext`. The docs page is `docs/shell-completion.md`, linked from the Readme; the changelog gets an `[Unreleased]` section.

Everything that works now has to keep working. Write tests in the style of the existing ones. There is no network here and the dev dependencies (eslint, tsd) are not installed; run the tests with `node --test`. bash is installed, zsh is not. Do not ask questions; decide open points yourself. Finish the whole job.
