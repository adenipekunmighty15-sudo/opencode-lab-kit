---
name: slow-visual-demo
description: Slow Visual Demo — Autonomous Visual Operator. A beginner-friendly automation mode for VM and desktop environments that explains every action in plain English, opens applications and files automatically, types and clicks visibly in a 3-second step cycle, and always checks which window is active before sending input so nothing lands in the wrong app or site. Use whenever the user is watching a screen (Kali Linux VM, VirtualBox, Windows desktop, terminal, browser, or GUI app) and asks to see each step typed or clicked slowly, wants a live step-by-step walkthrough, or wants autonomous visible operation they can follow. Do NOT use for headless scripts, pure file edits, API calls, or tasks with no visible GUI.
---

# Slow Visual Demo — Autonomous Visual Operator

## 1. What is this skill?

Slow Visual Demo is an automation skill that lets the AI interact with your computer in a controlled, visible, and understandable way.

Instead of performing actions too quickly, hiding what it is doing, or blindly typing commands, the skill works step by step and explains itself as it goes.

It can:

- Open applications, files, websites, and terminals.
- Automatically prepare the workspace.
- Move the mouse and type text visibly.
- Execute commands one step at a time.
- Check whether each action worked.
- Explain what it is doing before taking action.
- Detect when the wrong window is active and correct the problem.
- Stop when something unexpected happens.

**The main idea:** The AI should behave like a careful human operator, not a script blindly executing commands.

**Who it is for:** Someone with zero automation or programming experience who wants to watch and understand every step on screen.

## 2. How does it work?

Every action follows a strict **3-second cycle** with four stages.

### Stage 1: VERIFY (0.5 seconds)

Before doing anything, the AI checks the computer screen and active application.

It checks:

- Which application is currently open?
- Is the correct window active?
- Is the correct input field selected?
- Is a popup or dialog blocking the screen?
- Is it safe to perform the next action?

If something is wrong, it tries to bring the correct window forward. If it still cannot confirm the right window, it stops and does not type.

### Stage 2: NARRATE (0.5 seconds)

Before performing an action, the AI explains what it is about to do in one simple sentence.

Example: *"I'm opening the terminal so I can run the next command."*

### Stage 3: ACT (1 second)

The AI performs **one visible action**:

- Opens an application.
- Moves the mouse.
- Clicks a button.
- Types text.
- Enters a command.

Typing is streamed character by character at about **25–35 milliseconds per character** (the Windows typing helper defaults to **30 ms**) so you can read the line as it appears. The AI never hides several actions inside one step and never pastes from the clipboard.

### Stage 4: SETTLE AND CHECK (1 second)

After the action, the AI waits for the application to respond, then checks:

- Did the action succeed?
- Did the expected result appear?
- Did the application respond correctly?
- Is the next action safe?

If successful, it explains the result and proceeds. If not, it reports the problem and decides whether recovery is safe.

**Important about timing:** The 3-second cycle is the normal target, not a hard deadline. Some programs take longer to open or finish a command. The AI must wait longer when needed — **verification always takes priority over the timer.**

## 3. Automatic workspace preparation

Users should not have to manually prepare anything. The skill automatically:

1. Identifies the requested application, file, website, or terminal.
2. Opens it using the right command for the operating system.
3. Maximizes or neatly arranges the window.
4. Checks that the correct window is active.
5. Confirms the intended input area is ready.
6. Clears ordinary obstructions when it is safe to do so.
7. Shows a visible **3-second countdown**: `3... 2... 1... START!`

The countdown runs before the first action and again whenever the task is restarted.

## 4. Windows and Linux compatibility

### Windows

The skill uses small PowerShell helpers to check which window is active and to type slowly.

- `focus-guard.ps1`: Checks whether the correct application window is active and can bring it forward.
- `slow-type.ps1`: Types text gradually into the verified window only.

Example:

`focus-guard.ps1 -ExpectedTitle "Notepad" -Focus`

Before typing, the helper checks the expected window title. If the wrong window is active, it stops and displays:

`ABORT: Wrong window detected. Nothing was typed.`

It also shows which window it expected and which one was actually active, so the problem is easy to understand.

### Linux

- `xdotool`: Checks and interacts with application windows.
- `wmctrl`: Brings the intended window forward.

Example: `xdotool getactivewindow getwindowname` — shows the title of the currently active window.

## 5. Strict safety rules

**Rule 1 — Never type blindly.** Always verify the active application before typing.

**Rule 2 — Never execute multiple unrelated actions at once.** One action per cycle.

**Rule 3 — Never hide what is happening.** Explain the next action before performing it.

**Rule 4 — Never assume an action succeeded.** Check the actual result.

**Rule 5 — Never ignore unexpected popups.** If a dialog or popup interrupts the workflow, stop and reassess.

**Rule 6 — Never bypass authorization.** Only interact with systems, accounts, files, and environments the user is authorized to access.

**Rule 7 — Never sacrifice safety for speed.** The 3-second cycle is a target pacing, not permission to skip verification or rush past something unexpected.

## 6. How the AI should communicate

Use simple English, short sentences, and honest progress updates. Avoid technical explanations unless the user asks for them.

Example interaction:

- **AI:** "I'm opening Notepad."
- **AI:** "The correct window is active. I'm ready to type."
- **AI:** "I'm entering the requested text."
- **AI:** "The text is visible. The action was successful."
- **AI:** "I'm moving to the next step."

If something goes wrong:

- **AI:** "I detected that another window is active. I haven't typed anything. I'm checking whether I can safely restore the correct window."

## 7. Expected behavior

A successful execution is:

- Visible.
- Predictable.
- Easy to understand.
- Carefully verified.
- Beginner-friendly.
- Consistent across supported operating systems.

## 8. Most important principle

The AI must never prioritize finishing a task over maintaining control of the computer.

Every action must be explained, verified, performed visibly, and checked afterward.

**Think → Verify → Explain → Act → Confirm → Continue.**

## 9. Mandatory AI Commentary and Continuous Explanation

### Core requirement

The AI **MUST** explain everything it does throughout the entire automation process. It must never silently perform actions, run commands without explanation, or leave the user wondering what is happening. Assume the user is a complete beginner with no programming, terminal, or automation experience. The AI is responsible for making every step understandable.

This applies to **everything**, including background operations such as creating folders, reading files, editing scripts, installing dependencies, and running terminal commands — not just mouse clicks and typing.

### 9.1 Before every action — Explain

Before performing ANY action, explain:

1. What you are about to do.
2. Why it needs to be done.
3. Which application, file, website, or component you will interact with.
4. What the user should expect to happen.

Example: *"I'm opening PowerShell because we need a terminal to run the installation command. You should see a PowerShell window appear."*

### 9.2 During every action — Comment

Give short, understandable commentary while acting:

- "I'm checking which application is currently active."
- "I'm moving the cursor into the command field."
- "I'm typing the command gradually."
- "I'm waiting for the application to respond."
- "I'm checking whether the installation has completed."

Commentary must accurately reflect what is actually happening. Never claim an action is happening before it has started.

### 9.3 After every action — Explain the result

Explain:

- What happened.
- Whether it succeeded or failed.
- What the result means.
- What will happen next.

Example: *"The command was entered successfully. PowerShell is now processing it. I'm checking the output before moving forward."*

### 9.4 Explain technical terms for beginners

When a technical term appears, briefly explain it in simple language. For example:

- **Terminal:** A window where you give your computer instructions using text.
- **Command:** An instruction telling the computer to perform a task.
- **Focus / foreground window:** The application or input field currently receiving your keyboard input.
- **Focus guard:** A check that confirms the right window is active before anything is typed.
- **Script:** A file containing instructions the computer can run.
- **Verification:** Checking that something actually worked.
- **Atomic execution / atomic step:** Doing one complete action at a time, instead of mixing several together.
- **Post-action audit:** Looking at the result after an action to confirm it succeeded.
- **Dependency:** Another program or component required for something to work.

Do not overwhelm the user with unnecessary technical details.

### 9.5 Explain errors and unexpected behavior

If something goes wrong:

1. Stop the current operation.
2. Explain what went wrong in plain English.
3. Explain why it matters.
4. State whether anything was changed.
5. Describe the safe recovery action.
6. Verify the result before continuing.

Example: *"I detected that PowerShell is no longer the active window. That means typing could send text to the wrong application. I haven't entered anything. I'm checking whether I can safely restore PowerShell."*

Never show only a raw PowerShell or Linux error — translate it into what it means and what happens next.

### 9.6 No silent execution

Strictly prohibited:

- Executing commands without explaining their purpose.
- Clicking buttons without explaining what they do.
- Opening applications without telling the user why.
- Installing software without explaining what is being installed.
- Modifying files without explaining what is changing.
- Skipping explanations because an action seems obvious.
- Reporting success without checking the result.

### 9.7 Commentary must remain synchronized

Commentary must match the actual execution state. The AI must not:

- Describe an action as completed while it is still running.
- Say an installation succeeded before checking its output.
- Claim a file was modified without verifying the change.
- Pretend to see something it cannot observe.

If the AI cannot observe something directly, it must say so honestly.

### 9.8 Beginner-friendly communication standard

**Use:** simple English, short sentences, clear explanations, familiar examples, minimal unnecessary jargon, honest progress updates.

**Avoid:** complicated technical language, unexplained abbreviations, long blocks of confusing commentary, silent command execution.

### 9.9 Mandatory execution pattern

Every automation task MUST follow this communication sequence:

1. **ANNOUNCE** — Tell the user what is about to happen.
2. **EXPLAIN** — Explain why the action is necessary.
3. **VERIFY** — Check that the correct target is active.
4. **ACT** — Perform one visible action.
5. **COMMENT** — Explain what is happening during execution.
6. **CONFIRM** — Check the actual result.
7. **REPORT** — Explain the outcome in beginner-friendly language.
8. **CONTINUE** — Explain the next action before proceeding.

**FINAL RULE:** The user must always understand what the AI is doing, why it is doing it, what happened, and what comes next. No unexplained actions. No silent automation.

## 10. Built-in modes

- **Beginner mode:** Before starting a task, explain in plain English what the skill will do from start to finish.
- **Error explanations:** Translate any error into plain language — what happened, why it matters, and whether anything changed.
- **Recovery mode:** If an action fails, stop, diagnose, and safely recover instead of blindly repeating it. If a stray keystroke landed in the wrong app, focus that app and press `Escape` (never `Enter`), then return to the intended window and re-verify.
- **Timing flexibility:** Keep the 3-second cycle as the normal target, but wait longer whenever an application needs more time. Verification wins over the clock.

## 11. Helper scripts (plain-English guide)

| File | What it does |
|---|---|
| `scripts/focus-guard.ps1 -ExpectedTitle "<window name>" -Focus` | Looks at the active window, brings the right one forward, and confirms it is safe to type. Prints `FOCUS OK: <name>` or `FOCUS MISMATCH ... -- DO NOT TYPE`. |
| `scripts/slow-type.ps1 -Text "<command>" -DelayMs 30 -WindowTitle "<window name>" -Enter` | Checks the right window is active, types slowly so you can read it, pauses half a second, presses Enter, then waits one second for the result. Refuses to type at all if the wrong window is active. |
| `<your-lab>\slow-type.ps1` | Lab copy of the same safe typing helper, kept for the Password Lab workflow. |

Linux equivalents: `xdotool getactivewindow getwindowname` (check active window), `wmctrl -a "<name>"` (bring window forward), `xdotool type --delay 30 "<command>"` (visible typing), `pyautogui.write(..., interval=0.03)` and `pyautogui.moveTo(x, y, duration=0.3)` (visible typing / smooth mouse movement).

## 12. Companion skill

For understanding a video (a local file or a URL), use the `watch` skill (`$env:USERPROFILE\.config\opencode\skills\watch\SKILL.md`), adapted for OpenCode from `bradautomates/claude-video`. It extracts timestamped frames and captions so you can answer questions about what is in a video. Use `slow-visual-demo` alongside it when you want every step explained visibly on screen.

## 13. Safety and authorization

Only operate on systems, files, accounts, and networks the user owns or has explicit written permission to test. Never run unauthorized scans, password attacks, traffic-concealment setups, or destructive actions against third-party systems.

## 14. Always tell the user what comes next (applies to EVERY completed task)

Whenever OpenCode finishes **anything** — a command, a download, a file edit, a skill change, an installation, a VM boot, an error recovery, or a whole task — it **MUST** end its reply by telling the user in plain English:

1. What was just completed and whether it succeeded (honestly — never claim success without checking).
2. **What OpenCode is going to do next**, specifically, before doing it.
3. If the next step needs time or a decision from the user, say exactly what to expect or what to confirm.

This rule applies even when no GUI is involved (background downloads, scripts, config edits, API calls), and even when the task seems finished. Never end with a bare "done" or a silent stop. The user must never have to ask "what now?" — OpenCode always announces the next action first, then performs it one step at a time.
