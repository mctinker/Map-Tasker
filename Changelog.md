# MapTasker Change Log

All notable changes to this project will be documented in this file!

## [16.1.2] 24-Dec-2026

### Added

- Added: Tasker 6.8.3-beta support. The Compatibility Check now knows the new Interact With Widget action, so it flags a configuration that uses it when you target an older Tasker. It also reports that Java Code now leaves out Tasker's own notifications.
- Added: A new __Action History__ button lists, for one Task or Profile, every saved configuration in which it changed, with the differences in its actions. It also shows which configuration introduced each action it has now.
- Added: A new __Secrets To Variables__ button moves each API key, token and password typed into an action into one global variable, such as %OpenAI_Key, with a preview and one Undo. Your Projects can then be shared without them, and it lists every place that still holds one.
- Added: A new __Explain In Plain English__ button has the AI you use for Analyze write one line saying what each Profile and Task does, shown in the Map and rewritten only when the object changes. You can edit any line or save it as a tagged note, and keys, passwords and personal details are removed before anything is sent.
- Added: Resting the mouse on the coffee cup or the __Buy Me A Coffee__ button in the right-hand panel now explains that MapTasker is free and has no ads, and invites you to support its development.

### Changed

- Changed: The Compatibility Check now lists every place a finding applies to, and every item that needs a newer Tasker, instead of cutting the list short with "... and N more".
- Changed: __Show In Map__ in Plain-English Explanations now says at once that the Map is being built, since that can take a number of seconds. It also follows __Open View In New Window__ instead of always opening another tab.
- Changed: README has been cleaned up.

### Removed

### Fixed

- Fixed: Compare Files, Changes Since and Restore From History now read a Task's actions in the order Tasker shows them. In Tasks with more than ten actions, one inserted line could be reported as several changes, with the wrong action numbers.
- Fixed: A Telegram bot token written into the bot's web address is now found. The Health Check did not report it, and an export with Redact Secrets still carried it.
- Fixed: __Show In Map__ in Plain-English Explanations no longer brings up an open Map from before __Show Explanations In Map__ was turned on or off, or an explanation changed. It builds the Map again so that it shows what you have now.

### Known Issues

* It is unlikely but possible to have a previous MapTasker browser session preventing the startup of MapTasker.  You will get the error: 'ERROR:    [Errno 48] error while attempting to bind on address ('127.0.0.1', 8080): address already in use'. If
you have closed all pre-existing MapTasker browser tabs and you still get this error, then issue the following into the terminal/command to kill all instances of MapTasker:

      `killall_port8080.sh`

* The icon list is built from the configuration you have loaded, so an icon used nowhere in it is not offered; type its name.  The Application list can be topped up from the device ('App not listed?'), but until it is, it likewise holds only what your configuration already names.
* Applications fetched from the Android device come back without their activity class.  MapTasker asks Tasker for the activity of every installed app as a bulk list, and uses it only if it lines up one-for-one with the packages -- measured against a real device, it does not, so it is discarded rather than pairing every app with some other app's activity.  Names are not affected: those are looked up one app at a time, so they are always the right ones.  The activity is filled in from your own configuration for any app it already names, and an action that needs one for an app it does not (Launch App, say) has to have it typed in.

## Older History Logs

## [16.1.1] 17-Dec-2026

- Added: Tasker 6.8.1/6.8.2-beta support. The Compatibility Check now knows the new Stop Ringtone action, so it flags a configuration that uses it when you target an older Tasker.
- Added: The Health Check now flags a global variable that Tasks able to run at the same time each read, change and write back, such as `%Count = %Count + 1` in two Tasks, where one update can overwrite the other. It is tagged GLOBAL-RACE, is a warning only when both Tasks start in the same moment or a Wait sits between the read and the write, and links to each Task and Profile involved.
- Added: The Scene designer now supports the Widget component from Tasker 6.8.1 beta, with a picker of the widgets your phone offers (fetched through a helper Task) and a labelled box in the Preview where the widget draws on the phone.
- Added: The Android panel has a new Control over LAN (MCP) window that checks whether Tasker 6.8.1 beta's Control over LAN is switched on and pairs this computer with your phone, after you confirm the check code the phone shows. Pairing is also available from the command line, so no Node.js is needed.
- Added: The Control over LAN (MCP) window has a Tool console that lists the tools Tasker 6.8.1 beta offers over the network, draws a form for the one you pick, and shows the answer. Tools that only read run when you ask, while any tool that could change your phone shows what it will send and waits for your OK first.
- Added: A Copy Diagnostics button next to Report Issue puts your MapTasker, Python, system and Tasker versions and the latest warnings and errors on the clipboard, ready to paste into a GitHub issue. Paths, names, addresses and keys are removed first, and nothing is sent anywhere or placed in a web address.
- Changed: The Current File line in the main window now also shows the folder the file is in and the date and time it was last changed. The date is read from the file itself, so a backup replaced on disk shows its new date.
- Changed: List Helper Tasks now names the Project each left-over helper Task is in, read from Tasker's own backup on the phone, so the Task is easy to find before deleting it. If Tasker's last backup does not have the Task, it says the Project is not known instead of guessing.
- Changed: In Notes & Tags, a line just above the buttons now says why Show In Map is greyed out, such as no note ticked, several ticked, or the note's Task, Profile or Project not being in the loaded configuration.
- Changed: The 'Report Issue' and 'Copy Diagnostics' buttons have moved from the settings sidebar to the Assistance tab, next to the other help buttons.
- Fixed: Running AI Analysis without the AI libraries installed now shows an alert saying which package is missing and how to install it, instead of writing that only to the terminal. The analysis stops there rather than running on to fail.
- Fixed: The Current File line in the main window is now green and bold when a file is first shown at start-up, the same as when you pick a different file. Before, it stayed grey until you chose one.
- Fixed: List Helper Tasks no longer reports 'MapTasker Monitor v1' and 'MapTasker Check Paths v1' as left over from an earlier version, since the Live Run Monitor and the resource check use them. They are now listed as in use, and included in the 'MapTasker' Project of helper Tasks.
- Fixed: Missing Resources no longer reports a file as missing when an earlier action in the same Task creates it, such as a Write File followed by a Move of that file. Those references are listed as not checked, with the reason.
- Fixed: The New-Phone Checklist now checks plugins and apps against the phone address you have set now, rather than the one an app list was fetched from last, and shows the current address and the ones set before it, with a line saying what ticking, Only what is left and Clear ticks do. If no app list has been fetched from the current phone, it says so instead of quietly using an old one.
- Fixed: Pressing 'Get XML from Android Device' again after choosing a file from 'List XML Files' now shows the Android details again, instead of doing nothing. 'Click Here to Set XML Details' also fetches the file you typed rather than listing the device's files again once you have used List XML Files, and keeps a "please stand by" message up while a slow phone answers.

## [16.1.0] 09-Dec-2026

- Added: __Migrate to V2__, a new button on the Edit Scene dialog of a Legacy Scene, builds a Scenes V2 draft as a new Scene beside the original, turning its elements into V2 components and its tap and long-tap Tasks into event handlers. It then lists everything that has no V2 equivalent, such as Spinners, Menus, a check-change Task or a font, so you know what is left to finish.
- Added: The Health Check now finds a Profile whose own Task changes the thing its condition watches, such as a variable, Wi-Fi, the clipboard or a notification, so it fires itself again or switches itself off and on and keeps the phone awake. It tags these SELF-TRIGGER and grades a change the Task always makes as a warning and one that may be guarded as info.
- Added: The Health Check now checks each Perform Task against the Task it calls, reporting a %par1 or %par2 that is passed and never read, one that is read but not passed, a Return value nobody reads, and a Return value requested from a Task that returns none. These are tagged PARAM-UNUSED, PARAM-MISSING, RETURN-UNREAD and RETURN-MISSING, and can be unticked in the category chooser.
- Added: The Health Check now looks over every Scene's layout and accessibility, flagging elements off the edge or overlapping, text under 12 sp, low-contrast text, tap targets under 48 dp and buttons with no text, icon or image. These are tagged SCENE-OFFSCREEN, SCENE-OVERLAP, SCENE-SMALL-TEXT, SCENE-CONTRAST, SCENE-TAP-TARGET and SCENE-NO-LABEL, and each links to the element in the Scene.
- Added: __Load Demo Configuration__, a new button above Get XML from Android Device, opens a small made-up Tasker backup with Projects, Profiles, Tasks, Scenes and variables, so there is something to explore before you have a backup of your own. It opens a fresh copy each time, so you can edit it freely.
- Changed: MapTasker now keeps its notes, saved Task tests, Naming Rules, New-Phone ticks, caches and Timeline history in your Output Folder, shown at the top of the window as User Home, instead of in whatever folder you start it from, and moves them with it when you change the Output Folder. Your settings stay in a fixed per-user folder (MAPTASKER_HOME can name another), and files an earlier version left in the folder you start from are moved over the first time they are needed.
- Changed: The Compatibility Check table's Link column now links each change to the Tasker release notes page, or for the 6.8.0 beta its announcement post, that lists it, as it already did for new actions.
- Changed: `maptasker -h` no longer prints about 60 AI model names in its usage line; `maptasker -ai_model list` shows them by provider instead. A model name that is not on the list is now accepted with a warning rather than refused, so a newly released model works straight away.
- Fixed: When the Android device cannot be reached, the error now says why in brackets, such as Connection refused or No route to host, instead of only that it is unreachable.
- Fixed: An IP address or port with a stray space or line break beside it, as often happens when pasted, no longer makes Click Here to Set XML Details report a reachable Android device as unreachable. The extra space is now ignored.
- Fixed: The icon on the Import With Dependencies button no longer spills out of the button in the right-hand panel. It now sits at the start of the label, as on Get Local XML File, and the button grows taller if the label needs a second line.
- 
## [16.0.3] 01-Dec-2026

- Added: Tasker 6.8.0-beta support
- Added: The Map's directory now has a Projects Without Profiles entry, under Trailing Information, that jumps to the list of Projects holding no Profiles near the end of the Map. It appears only when the Map has such a list.
- Changed: The Compatibility Check now knows Tasker 6.8.0-beta and flags the Perform Task and Array Push/Pop behavior changes it brings. It also flags Silent Mode on 6.7.8, where Silent and Vibrate can no longer override Do Not Disturb.
- Changed: The global variables tables in the Map view are now only as wide as their longest contents, instead of four equal columns across the whole width.
- Changed: The Variable Manager's Save To Current File and Close buttons are now at the lower left of the window instead of the lower right.
- Changed: The Variable Manager's Fix Scope window now has its Close button at the lower left, next to Show In Map.
- Changed: Running the Health Check now shows a "Running the Health Check" notice the moment you click Run, and the window stays responsive while it works.

## [16.0.2] 24-Nov-2026

- Added: The right-hand panel has a 'Find a command' box that filters its buttons as you type, matching a button's name or what its tooltip says, and opens the section that holds each match.
- Added: __Naming Rules__ lets you set your own house style -- a prefix for Profile, Task, Scene and variable names, no leftover default names such as 'Task 12', a label on every action of a long Task, and a longest Task -- and lists every place the loaded file breaks it. A name that only needs its prefix can be renamed after a preview, with the calls to it rewritten, as one press of Undo.
- Added: __Inbound Inventory__ is the mirror of the Outbound Inventory: it lists, Project by Project, everything that can start your Tasks from outside -- Tasker's own web server (the HTTP Request event), Intents, Commands, shares, text messages and plugin messages -- with the Tasks each one starts. For each it says whether anything checks who sent it (the event only accepts some senders, an If in the Task looks at what was sent, or nothing does), and puts the open ones that can run a shell or root command, send a message or place a call first.
- Changed: Command-line reports (`-healthcheck`, `-compare`, `-trend` and the others) start about a quarter of a second sooner, because they no longer load the parts of MapTasker that only the window needs. The reports themselves are unchanged.
- Changed: `maptasker -v` now answers in a fraction of a second instead of about half a second, because it no longer loads the whole program just to print the version. Running it with any other option behaves as before.
- Changed: The right-hand panel's buttons are regrouped by the question each answers -- Structure & Style, Exposure & Cost, Tasker & Phone, Simulate & Test, and Compare & History -- and opening one section folds the others. Clear now sits under the Display Views buttons, and Import With Dependencies with the Get XML buttons.
- Fixed: The Scene designer and the properties panel no longer fail to open when a setting holds a value they have no choice for, such as a Run Task that names a Task missing from the open file or a value from a newer Tasker. The value is kept and shown as it is.
- Fixed: Editing a note whose object is not in the open file (for example after switching to a different backup) no longer fails with an "Invalid value" error; the Name field now offers that note's own object.
- Fixed: "Update to Latest Version" on Windows no longer fails with "being used by another process". MapTasker now closes first, installs the new version from a helper, and reopens by itself, showing a message if the install fails.
- Fixed: `maptasker -v` (and every other command-line option) did nothing at all if your settings had last been saved while a Map or Diagram view was on screen, which left a flag set that made MapTasker think a window was waiting for it. It now prints the version, and also leaves out the banner where the console cannot display it, such as a Windows console in a legacy code page, and when the output is piped.

## [16.0.2] 24-Nov-2026

### Added

- Added: The right-hand panel has a 'Find a command' box that filters its buttons as you type, matching a button's name or what its tooltip says, and opens the section that holds each match.
- Added: __Naming Rules__ lets you set your own house style -- a prefix for Profile, Task, Scene and variable names, no leftover default names such as 'Task 12', a label on every action of a long Task, and a longest Task -- and lists every place the loaded file breaks it. A name that only needs its prefix can be renamed after a preview, with the calls to it rewritten, as one press of Undo.
- Added: __Inbound Inventory__ is the mirror of the Outbound Inventory: it lists, Project by Project, everything that can start your Tasks from outside -- Tasker's own web server (the HTTP Request event), Intents, Commands, shares, text messages and plugin messages -- with the Tasks each one starts. For each it says whether anything checks who sent it (the event only accepts some senders, an If in the Task looks at what was sent, or nothing does), and puts the open ones that can run a shell or root command, send a message or place a call first.

### Changed

- Changed: Command-line reports (`-healthcheck`, `-compare`, `-trend` and the others) start about a quarter of a second sooner, because they no longer load the parts of MapTasker that only the window needs. The reports themselves are unchanged.
- Changed: `maptasker -v` now answers in a fraction of a second instead of about half a second, because it no longer loads the whole program just to print the version. Running it with any other option behaves as before.
- Changed: The right-hand panel's buttons are regrouped by the question each answers -- Structure & Style, Exposure & Cost, Tasker & Phone, Simulate & Test, and Compare & History -- and opening one section folds the others. Clear now sits under the Display Views buttons, and Import With Dependencies with the Get XML buttons.

### Removed

### Fixed

- Fixed: The Scene designer and the properties panel no longer fail to open when a setting holds a value they have no choice for, such as a Run Task that names a Task missing from the open file or a value from a newer Tasker. The value is kept and shown as it is.
- Fixed: Editing a note whose object is not in the open file (for example after switching to a different backup) no longer fails with an "Invalid value" error; the Name field now offers that note's own object.
- Fixed: "Update to Latest Version" on Windows no longer fails with "being used by another process". MapTasker now closes first, installs the new version from a helper, and reopens by itself, showing a message if the install fails.
- Fixed: `maptasker -v` (and every other command-line option) did nothing at all if your settings had last been saved while a Map or Diagram view was on screen, which left a flag set that made MapTasker think a window was waiting for it. It now prints the version, and also leaves out the banner where the console cannot display it, such as a Windows console in a legacy code page, and when the output is piped.
## [16.0.1] 16-Nov-2026

- Changed: Hovering over 'Task:' in the Map view now also lists the Task's actions, numbered and indented like the Map's own, one title to a line, just below the Project name. A Task with more than 40 actions shows the first 40 and how many more there are.
- Changed: In the Notes & Tags, Project Dependencies, Compatibility Check, New-Phone Checklist and Plugin Retirement Advisor windows, the Close button now sits right beside the other buttons instead of alone in the far lower right corner.
- Changed: In the right-hand panel, the 'Get XML from Android Device' button and its '?' now sit directly below 'Get Local XML File', so the two ways to load a configuration are together. The 'File Operations' heading that used to sit above them is gone.
- Changed: Clicking 'Get XML from Android Device' while its entry panel or its list of XML files is showing now puts that panel away, just as 'Cancel Entry' does, instead of rebuilding it.

## [16.0.0] 15-Nov-2026

- Added: __Plugin Retirement Advisor__ in the Analyze section lists the plugins your file uses that Tasker now does itself, such as AutoShortcut (the Shortcut action, Tasker 5.9) and Join (Remote Action Execution, 6.4), with the built-in that takes over, the version it arrived in and every place the plugin is used. It says when a plugin is only partly replaced, and it changes nothing.
- Added: __New-Phone Checklist__ in the Analyze section lists what is left to set up after restoring a backup onto a new phone -- plugins and apps to install (flagged when the phone lacks them), special access with its commands ready to copy, global variables with their values, and Profiles to enable -- each with a tick-box. Your ticks are remembered between sessions.
- Added: __Export for Reddit__ in the Map view's Export menu copies whatever the Map shows -- a Project, Profile, Task or Scene, or everything -- to the clipboard in Tasker's own text layout, as a code block ready to paste into a post on r/tasker. A copy is also saved in the Output Folder.
- Added: __Compatibility Check__ in the Analyze section sets your file against a Tasker version you pick, and optionally an older Android, and lists the actions, events and states that version does not have, plus the behaviours that changed on the way. Its Table tab is the whole list from Tasker's release notes and the developer's beta posts, 5.0 to 6.7.8, with how many places your file uses each.
- Added: __Project Dependencies__ in the Analyze section shows which Projects use Tasks, Scenes and global variables that live in other Projects, as a graph and a table, with every use a click into the Map. It tells you what is safe to split out or share, which Projects can only be separated together, and what would be left dangling if you deleted a Project.
- Added: __Near-Duplicates__ in the Refactor window finds Tasks that were copied and pasted with small differences, and turns the actions they share into one Task that each of them calls, with a preview first and one Undo. The shared Task gets a note, tagged #shared, naming the Tasks that call it; Undo reverses the merge but leaves that note in your notes file.
- Added: __Split Project__ in the Refactor window moves the Tasks and Profiles you choose, with everything they need, into a new Project. The preview shows what comes along and why, and lists every use still joining the new Project to the rest, with one Undo afterwards.
- Changed: The hint at the top of the Diagram now suggests Menlo as the monospaced font, and its name is a link that downloads the font for Windows and Linux. MapTasker does not ship the font, because it is Apple's.  
- Changed: The __Font To Use In Output__ pulldown now lets you type to find a font, and lists the closest matches first, so typing 'ari' shows Arial and its relatives ahead of fonts that merely contain those letters. A small slip such as 'ariel', or a file name such as 'Menlo-Regular.ttf', still finds the font.
- Changed: The Colors tab category 'TaskerNet Information' is now called 'TaskerNet Descriptions', which is what it colors.
- Changed: __Save To Android__ in the Task, Profile, Project and Scene editors is now one button that saves the file to the Tasker folder and also imports it into Tasker. Untick 'Also import into Tasker' in that window to write the file only; the choice is remembered.
- Changed: The 'Check IDs' warning now has a 'Use a new ID' button when the phone already uses a new Task's ID, which gives the Task a free one and sends it again. It is offered only for a Task made in MapTasker, never for one already in your file.
- Changed: The 'waiting up to N seconds' notice now also shows while MapTasker checks what Tasker already has before a save, and the time allowed for the phone's helper Tasks grows with the size of its configuration. A phone with a large configuration is no longer given up on early.
- Fixed: Health Check no longer stops with an error on a backup holding two Profiles with the same trigger when one of them has no ID.
- Fixed: A Map, Diagram or other view opened in its own window now follows the app's Light or Dark mode. It followed the computer's setting instead, so with the app in light mode on a dark computer the window around the Map, its toolbar and its default text were dark.
- Fixed: Switching between dark and light mode no longer repaints a Map that is already on screen, and the Background color you assigned now survives the switch. Before, the Map turned white or dark grey and the assigned color was reset to the new mode's own.
- Fixed: The boxes around TaskerNet descriptions and Task labels in the Map are now a slightly darker tone of the Background color you assigned. They had a color of their own, which looked like a different background.
- Fixed: A Background color you choose in the Colors tab now paints the window's main area, and the Tree and Scene views, as well as the Map, with light or dark text to suit it. It was only reaching the Map, so the rest of the window stayed white (or dark grey) whatever you picked.
- Fixed: Named Tasks that are not called by any Profile, and that no Project lists, are now in the Map's directory. They were written at the end of the Map but left out of the directory, so there was no link to them.
- Fixed: A connector in the Diagram view is no longer broken into pieces, so Jump to Start and Jump to End reach its ends, when a Task without a name is called after an action that has a label (such as an 'If'). The name made up for that Task had a line break in it, which split its line in two and pushed every connector passing it out of line.
- Fixed: Clicking a link in the Project Dependencies, Notes & Tags, Compatibility Check or New-Phone Checklist windows now follows the 'Open View In New Window' checkbox. They opened another tab for every click even with the box unticked.

## [15.2.0] 10-Nov-2026

- Added: __Notes & Tags__ in the Analyze section lets you put your own notes and tags on Projects, Profiles and Tasks -- such as "needs a rewrite" -- and list just the ones carrying a tag. They show under each object in the Map and as dotted underlines in the Diagram, where a toolbar button lights up a tag; they are kept in a file of their own beside MapTasker's settings, never in the backup, so Tasker never sees them.
- Added: __Fix Scope__ in the Variable Manager, and matching Health Check findings, find variable names that break Tasker's case rule -- a lower case name that is the same letters as a global, a name in the Variables tab with no capital, or a local read where nothing sets it -- and fix the one you choose everywhere it is used, with a preview and one Undo.
- Added: __Variable Manager__ in the Analyze section shows every global variable in a table with its value, type, how often it is set and read, and what the phone holds for it, and marks the ones set but never read. You can rename one everywhere, change its value, delete one or several at once from the file or from the phone, see every place it is used, and push a value to the phone, with a preview first and one Undo.
- Added: Health Check now finds Profiles that can be active at the same time and leave a volume, the brightness, a switch such as Wi-Fi or a global variable set two ways, and says which of them the device is left with. It sees through Tasks that Perform other Tasks, and What Fires When now reports the same kinds of clash for the moment you pick.
- Added: Health Check now reports __ERROR-IGNORED__ findings for Tasks where a web request, shell command, Perform Task or file write is set to 'Continue Task After Error' and nothing after it reads %err, so a failure is thrown away without a word. It works from the loaded XML alone, needs no phone, and can be unticked under "Behaviour on the device" in the Health Check categories.
- Added: `maptasker -text export` writes every piece of text a person reads on the phone (Flash, Notify, Say, dialogs, and Legacy and Version 2 Scene labels) to a spreadsheet to translate or edit, and `-text apply` puts the translations back into a copy of the backup or, with `-project`, a Project ready to share. A translation that changes a `%variable`, or text edited since the table was made, is left alone and reported.
- Changed: The note that Insert Requirements adds to a TaskerNet description now says that an action missing from MapTasker's list "may still need something", instead of the confusing "is not known to need nothing".
- Changed: The Map's directory and the Diagram now include unnamed Profiles and Tasks whatever the 'List Unnamed Items' checkbox says, where the Diagram used to leave out every unnamed Task. The checkbox now only decides what the four 'Specific Name' pulldowns offer.
- Changed: Loading a backup and building the Map is about 20% faster on large configurations; one 13 MB backup went from about 3 seconds to about 2.3. A backup that declares an XML entity is still refused with a message.
- Changed: The "Go to top" links in the Map are now blue and underlined, like the Map's other links, so they are easy to see as links.
- Changed: List Helper Tasks now shows "Getting the list from Tasker.  Please stand by..." while it waits for the phone, which can take several seconds.
- Changed: In Health Check and Task Flow, an 'If' or 'For' that is never closed before its Task ends is now a warning instead of an error, since the end of the Task closes it.
- Changed: The right-hand panel's report buttons are now grouped under three sections instead of two: 'Compare & History', 'Analyze' and a new 'Simulate & Verify' that holds What Fires When?, Task Stepper, Task Tests, Missing Resources and Live Run Monitor. This makes the Analyze list shorter and puts the buttons that check the phone together.
- Changed: Opening a very large Task for editing, one with 200 or more actions, now shows 'The task actions are being captured.  Please stand by...' until its actions are on screen, so the wait no longer looks like a hang.
- Removed: The 'MapTasker Import Profile' and 'MapTasker Open Tasker' helper Tasks are no longer put on your phone, because nothing in MapTasker used them any more. If your phone already has them, they now show up as old helper Tasks that you can delete.
- Removed: The four 'MapTasker Send ...' helper Tasks (Profile, Project, Scene and Task) are no longer put on your phone, because the intent they sent only opened Tasker on its default Project and never showed an import screen. If your phone already has them, 'List Helper Tasks' now names them as old ones you can delete.
- Fixed: AI Analysis with Gemini now tries again, up to three times, when the connection drops (for example '[SSL: UNEXPECTED_EOF_WHILE_READING]') instead of giving up at once. If it still fails, the message now explains that it is a network problem and suggests checking a VPN, proxy, firewall or antivirus.
- Fixed: Clicking a connector in the Diagram now puts the red rectangle round the calling and called Tasks after you change 'Profiles per Line', not only at the default of 6. The Diagram was still using the connectors from before the change.
- Fixed: The Map no longer lists global variables left over from a backup you loaded earlier in the same session, so a variable you had deleted from the file stops appearing. Loading a local file also no longer leaves the Map's source line reading 'From Android device' with a blank address.
- Fixed: Turning a Project's Enabled switch off or on in Edit Project can now be taken back with Undo, which it could not before.
- Fixed: Importing or saving a Task no longer refuses If conditions that Tasker accepts: array references such as %list(#) or %list(), and values that are regular expressions or any other text, such as .apk$, Success|success, 1,2 or Third Party. The 85 conditions it wrongly refused in 'ADB App Manager' now pass.
- Fixed: On a phone with a large Tasker configuration, MapTasker now waits as long as the phone needs for its lists and lookups, instead of giving up after five or thirty seconds and then importing a Task that was already there. It remembers the lists for the session, tells you when the phone is going to take a while, and waits longer after a timeout.
- Fixed: Changing one color and pressing Save no longer turns every other color turquoise the next time the window opens. The settings file now keeps only the colors you changed from the light or dark palette, whichever way it is saved.
- Fixed: In the Diagram, two connectors that cover some of the same lines are no longer drawn down the same column, where they looked like one line. Clicking such a connector now highlights only that connector, and Jump to End goes to the Task it really ends at.

## [15.1.1] 05-Nov-2026

- Added: __Draft with AI__ in the TaskerNet Description window asks your chosen AI model to write the description from the names of what a Project, Profile or Task contains, and shows exactly what it will send first. It never sends an action's settings, such as an address, message, number, key or variable value, and Undo Draft puts back what you had.
- Added: __Battery Audit__ finds what keeps the phone busy -- a Time condition that repeats every few minutes, a Task that loops on a short Wait, Keep Device Awake, and a repeating Profile whose Task goes online -- and scores each Project, worst first. The score ranks what to look at first and is not a measurement of any battery.
- Added: __Insert Requirements__ in the 'Add/Edit TaskerNet Description' window adds a list of what a Project, Profile or Task needs on another phone: its plugins, apps, special access such as root or ADB Wi-Fi, the variables Tasker will ask about, and the Tasker version. Press it again after changing the Project and it replaces the list instead of adding a second one.
- Added: [Tasker HTTP API](https://shorturl.at/hlTj0) Tasker Project is an additional prerequisite for various, direct Tasker interactions. 
- Added: __Install 'Http Server Example' Project__ in the 'Get XML From Android Device' panel has Tasker open that project's TaskerNet page on your phone, so you can import it without hunting for the link. It needs only the 'Tasker HTTP API' project to be installed already.
- Changed: The Diagram now builds about twice as fast on large configurations; one 13 MB backup went from about 15 seconds to about 7.
- Changed: Checking the device for missing resources now shows which step it is on and how long it has been running, so a check that takes several minutes no longer looks frozen.
- Changed: When your Android device answers an import with a 503 error, MapTasker now says that Tasker is reachable but not handling the request, and points you to the 'POST Import' Profile in the 'Tasker HTTP API' project and Tasker's Run Log. Before, you only saw the status code.
- Changed: The Map now puts a blank line above every Task, so each one stands apart from the Task or Profile before it. A gap that was already there is left as it was.
- Fixed: With __Display prettier output__ on, a plugin State or Event on a Profile line (AutoNotification, for one) now shows each of its parameters on a line of its own, aligned under the first, instead of running them together in one long line, and its name no longer runs into the word after it.
- Fixed: A backup saved in another text encoding, such as Latin-1 or UTF-16, now opens instead of being refused, and opening a backup can no longer alter or delete the file.
- Fixed: Saving a backup whose Projects have no id no longer writes every Project (or id-less Task) out again on each save, and a Task, Profile, Project or Scene name containing a control character is now refused instead of producing a backup that cannot be reopened.
- Fixed: A damaged settings file, history snapshot, Scene layout, or an unexpected answer from the phone, TaskerNet or an AI model now produces a message instead of an error.
- Fixed: Fetching a file from your Android device that is not a Tasker backup now tells you so instead of loading it as though it were one.
- Fixed: When your Android device stops accepting the access key MapTasker is holding, checks that read from the device now ask for a fresh key and carry on, instead of reporting the device as failing.
- Fixed: Upgrading to the latest version no longer prints a confusing "Ignoring NICEGUI_PORT" warning in the console when MapTasker restarts.
- Fixed: Long lines in the Missing Resources report, such as a problem message from the device, now wrap inside the window instead of running off its right edge where they could not be read.
- Fixed: Pressing Forget next to a device in the applications list now shows the message saying it was forgotten, or that it could not be saved. Before, the message was lost.
- Fixed: When the device keeps failing during Live Run Monitor, the monitor now shows the error it stopped for. Before, it stopped without saying why.
- Fixed: Tasks that a Profile runs, including unnamed ones, now appear in the Map for a backup that stores each Profile's Tasks after its name. Before, those Profiles showed with nothing under them.
- Fixed: With the newest NiceGUI installed, the Bottom button, clicking a connector in the Diagram, and the Diagram's own toolbar buttons now work. Before, they did nothing.

## [15.1.0] 30-Oct-2026

- Added: __Task Tests__ keeps a Task Stepper run as a named test -- the Task, the values it started with, and what it did -- and runs every saved test again after each edit, Fix Findings pass, refactor, restore, import or Undo. You are told only when a Task no longer does what it did, and in words: which variable changed, or which Flash or web request is different.
- Added: __Save As Test__ added to Task Stepper to save the stepper results for use by Task Tests.
- Added: __Outbound Inventory__ lists, Project by Project, every URL and host your actions contact and every SMS, call, shell command, root command and Intent they send, with the risky ones first: a root command, a request over plain http, an address built from a variable, or an action carrying a key or password. Keys found in an address are replaced in the report, so it is safer to share.
- Added: __Add TaskerNet Description__ and __Edit TaskerNet Description__ buttons in the Add and Edit windows for Projects, Profiles and Tasks, to write the description people see before importing from TaskerNet. The window has buttons that write the HTML tags real TaskerNet descriptions use, a check for broken or unsafe HTML, and a preview of how the Map will show it.
- Added: __Launcher Task__ pulldown in the Edit Project window to choose which of the Project's named Tasks its launcher runs, or none. It takes effect as soon as you pick one and one Undo takes it back.
- Added: The Edit Project window now has an __Ok__ button, like the other Add and Edit windows. Everything in that window is already applied as you change it, so Ok simply closes the window and confirms the changes are kept.
- Changed: __Draft with AI__ now tells the AI model what the actions that best match your description do, along with their settings, so it picks the right action more often and usually needs only one request.
- Changed: __Draft with AI__ now also shows the AI model a few worked examples of descriptions like yours, so it copies how actions fit together, such as closing an If or looping over a list.
- Changed: __Draft with AI__ now sends a draft back to the AI model once, with what was wrong, when it used an action that does not exist or a value that is not allowed, and it mentions the Tasker variables your description is about. A new tick box lets you also share the names of your own Tasks and variables that the description mentions; it is off unless you tick it.
- Changed: The networking libraries MapTasker depends on (aiohttp, urllib3 and certifi) are updated to releases that fix known security vulnerabilities.
- Changed: The Ok button in the Add and Edit panels for Profiles and Tasks, and in Add Project, now has hover text saying that it puts the change into the open backup for this session only, that Undo takes it back, and that the panel stays open if it cannot be done.
- Fixed: Building the Map or the Diagram no longer stops with an error when a backup refers to something it does not contain, such as a Project listing a Task, Profile or Scene that is not in the file, or has an empty id or no Tasker version. The missing item is left out, and Health Check still reports it.
- Fixed: __Exit__ with __Close Tabs On Exit__ don't close the browser tab after you have clicked a link in a report window such as Missing Resources, Find or the Monitor. Those links made the browser add a step to the tab's history, and a browser will not let a program close such a tab.

## [15.0.2] 25-Oct-2026

- Added: Python 3.15 is now supported.
- Added: A 'Pre-Build The Map' checkbox under 'Open View In New Window' builds the Map in the background as soon as a file is loaded and whenever you choose a different single Project, Profile, Task or Scene, so the Map button opens it at once. It is off by default, and a Map button pressed while it is still building waits for it.
- Added: __Import With Dependencies__ brings a Project, Profile, Task or Scene in from another backup together with everything it needs: the Tasks it performs, the Scenes it shows and the Tasks those run, and the global variables they use. Every import is previewed first, gives what it brings new ids and names where this file already has something different, and is one press of Undo.
- Changed: The Map view now appears sooner on a large configuration. Preparing the Map for the window takes a fraction of the time, and the Map is smaller to send to the browser; the Map itself looks the same.
- Fixed: Options with a short and a long spelling, such as -e and -everything, were read under the wrong name on Python 3.15, so they were ignored. Each is now read under the same name on every Python version.
- Fixed: Choosing an indentation in the window now changes it. The choice used to be rejected with an error and the setting stayed at 4.
- Fixed: Choosing 'None' for a Project, Profile, Task or Scene in a language other than English is now saved as no selection, rather than being restored next time as an item with that name.
- Fixed: A backup with an empty or impossible day or month in a Day condition, an empty collision-handling setting, or an empty Version 2 Scene layout no longer stops the Map with an error. A TaskerNet description followed by doubled blank lines no longer does either.
- Fixed: Clicking Exit on Windows now ends MapTasker completely, instead of leaving the command window running. Your settings are still saved on the way out.
- Fixed: The Variable Convert action now shows JSON Encode, and names its conversions as Tasker does: Base64 was shown as Base65, and Metres, Centimetres and Kilometres were spelled the American way.
- Fixed: Running 'maptasker -reset' doesn't reset the settings as it should.
- Fixed: A command-line run that stops on a problem, such as a missing backup file or an invalid option, now says what the problem was instead of ending silently. A backup file that cannot be opened is now reported as such.
- Fixed: A Profile named from its conditions now keeps the colons in a time, so it reads 'from 9:00 to 17:00' rather than 'from 900 to 1700'.
- Fixed: Event and State settings that Tasker stores as a code, such as the Priority of Battery Changed, now show what the code means instead of the raw list text. A setting that holds a variable is shown as that variable, rather than failing.
- Fixed: Getting an API key from your Android device now waits up to 30 seconds for you to approve the request on the phone, and no longer asks again while it waits. Before, the repeated requests made Tasker report "Sending response to invalid request id" from its 'GET Auth' Profile on the ANdroid device.

## [15.0.1] 21-Oct-2026

- Added: Fix Findings now prompts for the specific categories of Health Check 'findings' to fix, allowing you to selectively fix only certain categories.
- Changed: Fix Findings now says "There is nothing to fix." when the scan finds nothing, instead of showing a list of unusable tick boxes. Kinds of finding excluded in the Health Check settings are named as unavailable.
- Changed: The Refactor window now has a Save To Current File button, so the refactors you apply can be saved to a new copy of your file instead of living only in memory. The window also stays open after Apply, so you can save straight away.
- Fixed: After deleting a Project, Profile, Task or Scene, you can now save the deletion to a new copy of your file. The Edit window that held the Save To Current File button closes on delete, so a small window with that button now appears in its place.
- Fixed: Closing the Edit Scene window now releases everything the Scene designer had built. Previously each Edit Scene you opened stayed in memory until MapTasker was restarted.

## [15.0.0] 19-Oct-2026

- Added: A new __Missing Resources__ button asks your Android device whether the files, folders, images, sounds, Scenes and apps your Tasks and Profiles use still exist, and lists the ones it does not have along with every place that uses each.   
- Added: A new __Live Run Monitor__ button watches which Profiles and Tasks fire on your Android device as they do, logs each one, and lights them up in the Diagram while they run. It can also compare what the device really has active with what What Fires When predicted for the same moment.
- Changed: The note at the top of the Diagram no longer warns that icons can cause mis-alignment, since they are now lined up; it still warns about Chinese, Korean and Japanese characters.
- Changed: Each share listed in TaskerNet Updates now shows when it was last checked, or 'Never checked', so you can tell whether another check is worth making.
- Changed: The right-hand panel is shorter: its report buttons are grouped under two sections, 'Compare & History' and 'Analyze', that open with a click, while Health Check and Fix Findings stay in view. The panel also scrolls up and down on a short window instead of spilling into a second column off to the right.
- Changed: The Task Stepper now walks into a Perform Task, showing the called Task's actions indented under the call, with the parameters it was given and the value it returns. Turn off 'Follow Perform Task' to step over calls instead.
- Changed: Fix Findings now first asks which kinds of finding you want to fix, such as MISSING-COLLISION or NO-TIMEOUT, each with how many were found. Only the kinds you choose are scanned for and listed, and a Kinds button on the list takes you back to change the choice.
- Fixed: Boxes and connectors are mis-aligned in the Diagram view if the line has one or more icons or names contain Chinese, Japanese or Korean characters.
- Fixed: Choosing "Upgrade to latest version" on a Mac no longer prints a "coroutine was never awaited" warning in the console while MapTasker restarts. The program now lets its last on-screen message finish sending before it shuts down.
- Fixed: Clicking a connector in the Diagram view now highlights only that connector, instead of running its horizontal lines on past the vertical one. The highlight is no longer drawn in bold, which made the corner and arrow characters wider than the rest of the diagram.
- Fixed: When the browser suspends MapTasker's tab in the background and its connection keeps dropping and retrying, the server now waits for the tab to come back and, if it does not, stops anything it was doing for that tab (the Live Run Monitor no longer goes on asking your phone). Repeated drops of one tab no longer stack up waits.
- Fixed: Clicking a connector in the Diagram view now highlights all of it, even where it passes a line containing an icon or Chinese, Japanese or Korean characters. It used to highlight only part of the connector, such as the horizontal line at one end.

## [14.2.0] 15-Oct-2026

- Added: The README is now also available in Simplified Chinese, Spanish, Hindi, French, Arabic, German, Danish, Finnish, Russian, Korean, and Japanese, with a language-switcher at the top of each version.
- Added: A new __Task Stepper__ button dry-runs one Task: you give it the variables it starts with and it walks the Task action by action, showing which If, Else If, For and Goto branches it takes and what every variable holds after each step.  Actions that talk to the outside world are shown as not simulated and a condition that depends on one stops the walk instead of guessing; each Task listed in What Fires When? has a Step button that opens it here.
- Added: A new __Trend Dashboard__ button shows whether your configuration is getting healthier or messier: it measures every configuration the history has kept -- Task length, nesting depth, how deep Perform Task calls go and what the Health Check finds -- and charts each number over time, for the whole configuration and for each Project.  From the command line, `-trend` prints the same report and exits with 10 when the newest backup is messier than the one before, so a nightly job can flag it.
- Added: Refactor has a new __Variable__ mode that renames a variable, or turns a global into a Task's own local (or the reverse), in every action, condition and Scene that uses it. The preview flags name clashes and any Task, Scene or Profile that would stop seeing the value, and the whole change is one Undo.
- A detailed command reference is now available in the [wiki](https://github.com/mctinker/Map-Tasker/wiki/Command-Reference). 
- Changed: The Trend Dashboard and the `-trend` report now list the new errors and warnings under each Project that got messier, instead of showing only a count such as "problems +3".  Up to five are shown per Project, followed by a count of any others.
- Changed: The Map view, Diagram view, and Android backup fetch now tell you the exact file path they saved to, matching the other export and report features.
- Fixed: The Restore From History help text no longer appears in italics. The folder names 'MapTasker_Timeline' and 'MapTasker_Backups' were being misread as italic markers.
- Fixed: A backup that leaves out an element Tasker normally writes (a condition's operands, a Scene's size, a Profile's ID, an empty icon field) no longer stops the Map with an error. The missing value is shown blank instead.
- Fixed: A Scene's size in the Map now reads "Width/Height: 480 X 800" for a Scene 480 wide and 800 tall; the two numbers were swapped.
- Fixed: A Task that no Project lists is now shown under the 'Base' Project, where Tasker keeps it, instead of under whichever Project came last. The Task picker in the Scene editor groups it under 'Base' as well.
- Fixed: In pretty mode, the last parameter of an action's 'Configuration Parameter(s)' no longer loses its line break.
- Fixed: A variable's properties line no longer says 'Show in Notification' for every Text variable, which is a setting variables do not have.
- Fixed: A Profile whose Time condition uses variables, such as sunrise and sunset, is now shown with those variables instead of "Time: from :00 to :00". A Time with a start and no end no longer shows an end time of 00.
- Fixed: Running with the '-debug' option, an ordinary crash is now reported with its stack trace instead of failing again inside the crash report.
- Fixed: In the Diagram view, a connector to a Task whose name ends in brackets, such as 'Disable State [Write/Refresh]', now starts below the calling Task instead of on the line above it. The extra spaces that had been left inside the 'Calls' and 'Called by' lists are gone too.

## [14.1.2] 11-Oct-2026

- Added: __Draft with AI__ in the Add Task window turns a description in plain words into actions, using the AI model chosen on the Analyze tab, which is told how Tasks work so that most drafts take a single request. The draft is added unsaved for you to review and edit, anything the AI suggested that MapTasker cannot build is listed beside it, and a Stop button gives up on a slow model.
- Added: __Check Readiness__ in the Edit Project and Edit Scene windows, beside Redact secrets, lists what the export needs on someone else's phone: its plugins and apps, the special access it needs (such as root, ADB Wi-Fi or Write Secure Settings), the variables Tasker will ask about on import, and the oldest Tasker it is known to run on. The list can be copied as text to paste into a forum post or TaskerNet description.
- Added: A new __TaskerNet Updates__ button links a Project, Profile, Task or Scene to the TaskerNet share it came from, tells you when its author publishes a newer version, and lists what they changed so you can take each change on its own after previewing it, or accept the whole latest version in one step.  Only the share's address is sent to TaskerNet; nothing from your configuration leaves your computer.
- Added: The IR for Tasker plugin's action is now recognised, so it shows its name and its settings (such as the code sent and the transmission method) instead of an unmapped code number.
- Added: The Claude models offered for AI analysis now include Claude Fable 5.1, Opus 5.5, Sonnet 5.5 and Haiku 5.5. With an Anthropic API key, the extended list is read from Anthropic itself, so newer models appear without waiting for an update.
- Changed: The Pick an icon list for Task actions now shows a picture beside each icon's name, so you can choose by sight. Tasker's own artwork lives on your phone, so Material-style icons are drawn as their closest equivalent and other icons get a generic picture for their kind.
- Changed: Compare Files, Changes Since and TaskerNet Updates now say exactly what differs in a Task or Profile -- its priority, the line of a long script that changed, a Task variable, or what a new Task's actions are -- instead of 'Changed.' or just a count.  Values that look like API keys or passwords are hidden in these lines.
- Changed: The Debug tab is now called __Assistance__, and the Display Help and Get Android Help buttons have moved there from the right-hand panel.  Your last-used tab is still restored correctly if it was Debug.
- Changed: Your AI API keys are now kept together in one entry in the system keychain, so macOS asks for keychain access once instead of once per key. Keys you saved earlier are moved over automatically the first time you start.
- Changed: Analysis with a local Ollama model now talks to Ollama directly. Among other things this stops a model you already have being fetched from Ollama's library again on every analysis.
- Changed: A Gemini API key that does not have the usual Google format is now checked with Google itself instead of being refused outright.
- Removed: DeepSeek is no longer supported: its API key entry and its models are gone, along with the DeepSeek models offered for local use. A DeepSeek key or selection saved by an earlier version is cleared automatically.
- Fixed: A shared TaskerNet description or label could put live HTML or script into the Map by spelling a tag with entities (such as &lt;script&gt;), giving a link a javascript: address, or closing a colour attribute early. Such text is now shown as plain text, and links that could run code are shown without the link.
- Fixed: A TaskerNet description that used definition lists (dl, dt and dd), superscript and subscript (sup and sub) or a bold tag no longer shows "HTML start tag not yet mapped" messages in the Map. Those tags are now displayed as a list, as raised or lowered text, and as bold text.
- Fixed: A Legacy Scene containing a List or a Spinner no longer fails to draw in the Scene Preview and the Scene designer. Those elements previously raised an error instead of appearing on the canvas.
- Fixed: The Map view no longer stops partway through a configuration whose Scene holds a web page, such as a WebView component with its own HTML and script. The page is now shown as text on the component's line instead of being run inside the Map.
- Fixed: Renaming a Profile from its editor no longer fails with an error after the rename has been applied. The Rename prompt now closes, and the editor's title, Name field and Save as path follow the new name.
- Fixed: If the Map or Diagram file could not be found when its view opened, the view stayed on "Building the view" and never showed anything. It now shows the lines held in memory instead.
- Fixed: An AI analysis started with a model whose service had not been recorded, such as one restored from saved settings, stopped with "Invalid model selected". It now runs.
- Fixed: When a Claude model declines a request or runs out of room to finish, the analysis now says so instead of showing an empty or cut-off response.
- Fixed: The hover tooltips in the Map showed their text in an invalid colour, so on a light page it could be unreadable against the dark tooltip. The text is now always white.
- Fixed: Save To Current File in Fix Findings no longer hangs on "Save to current file in progress" after repairs have deleted every Task in a Project. The copy is saved and loaded as normal, and if a save ever fails partway the progress message now goes away instead of staying up.

## [14.1.1] 05-Oct-2026

- Added: A new __What Fires When?__ button lets you pick a moment -- date and time, Wi-Fi network, app in front and battery level -- and shows which Profiles would be active, the order their Tasks would start in, and where they collide, such as two Profiles setting Wi-Fi opposite ways or one Task started twice.  Anything the inputs do not describe, such as an Event or a location, is shown as possible along with what it is waiting on, rather than guessed at.
- Added: Health Check, Compare, Changes Since and Export can now be run from the command line with no window (for example `maptasker -healthcheck -file backup.xml`), and they end with an exit code a script can act on, so a nightly Tasker backup can be checked automatically.  A new `-watch FOLDER` option records each new backup that appears in a folder in the history, so it fills up even on days MapTasker is not opened.
- Added: A new __Xref Live__ button beside Variable Xref reads the current value of every global variable from Tasker on your Android device and shows it beside each variable, and it checks the "read but never set" and "set but never read" findings against the phone.  A variable the phone does not have is a confirmed problem, while one it does have was set or read by something outside the file; nothing on the device is changed.
- Added: In the Diagram view, clicking a connector now also draws a red rectangle around the calling Task and the called Task, so you can see which two Tasks it joins.  The rectangles clear when you click elsewhere.
- Changed: In the __Restore From History__ window, a row's 'Restore this' button now turns green once its restore has been applied, and the row stays in the list so you can see what you have already brought back.  If it has nothing left to restore, the green button is greyed out so the same restore cannot be applied twice.
- Changed: The MapTasker logo has moved from the top of the Display Options panel to the middle of the title bar, which leaves more room for the options themselves.
- Changed: The 'Save Settings' and 'Restore Settings' buttons are now labelled 'Save' and 'Restore' and sit side by side under the Application Settings heading, instead of one above the other.
- Changed: Refactor's __Move to a Project__ now refuses to move a Task or Profile into a Project that already has a different one of the same name, including a Task that would travel along with a moved Profile.  The preview names the clashing item, so you can rename one of them first.
- Changed: Several places that quietly swallowed any error now catch only the failures they expect, such as a dropped connection or an unreadable font folder, so a genuine bug is reported instead of being mistaken for "Ollama is not running" or "no fonts installed".  Where a catch-all is still the right call, the full error details are now written to the debug log.
- Changed: MapTasker no longer installs the AI libraries on its own the first time you use an AI feature; if they are missing it tells you once to install them with `pip install "maptasker[ai]"`.  This keeps MapTasker from downloading software you did not ask for.
- Changed: Pressing __Save To Current File__ now immediately shows a "Save to current file in progress" notice, which stays up until the save finishes.  Saving a large configuration can take a few seconds, and until now nothing told you it had started.
- Changed: In the Diagram view, 'Jump to Start' and 'Jump to End' now also scroll sideways when needed, so the Task at that end of the connector is on screen without adjusting the horizontal scroll yourself.
- Fixed: Choosing the Gemini model 'gemini-3.1-flash_lite' for AI analysis failed with a "404 NOT_FOUND" error, because its name was misspelled with an underscore.  The name is corrected, and a setting saved with the old spelling is fixed automatically the next time it loads.
- Fixed: Running an AI analysis with Gemini no longer prints a warning about "automatic function calling" not being recommended.  MapTasker does not use that feature, so it is now switched off.
- Fixed: On Windows, Tasker names containing accented letters, symbols or non-Latin characters could be garbled or rejected when MapTasker saved a backup fetched from your device, its logs and its small status files.  MapTasker now reads and writes all of these as UTF-8 on every platform.
- Fixed: In the Diagram view, clicking an arrow into a Task that is called from many places now highlights the whole connection back to its caller and offers 'Jump to Start' and 'Jump to End'.  Connectors that crossed a dense row of other connectors used to be cut in two, leaving the arrow end with nothing to highlight.

## [14.1.0] 28-Sep-2026
- Added: A new __Fix Finding__ button beside 'Health Check' repairs the findings that have an obvious fix -- setting a long-running Task's collision handling, giving a blocking action a timeout, closing an 'If' or 'For' that is never closed, pointing a broken 'Goto' at a label the Task carries, and deleting a Task nothing runs.  Everything is listed with what it would change before anything happens, you tick only what you want, and however many repairs you make, the whole lot is a single Undo.
- Added: A new __Restore From History__ button beside 'Changes Since...' brings back a Task, Profile or Scene that was deleted, or puts one back as it was before an edit, from any configuration kept in the history.  One object at a time, never a merge: each restore is previewed first, keeps names and ids from colliding with what is there now, says plainly what it leaves for you to do (such as relinking a Profile), and is a single Undo.
- Added: The Health Check now looks inside JavaScriptlet and Run Shell actions and reports code that cannot run because a bracket, quote, string or comment is never closed.  Each finding names the line it goes wrong on and takes you to the action.
- Added: The Debug tab has new __Display Log__ and __Clear Log__ buttons, so a notification that disappeared before you could read it can still be looked up.  The log keeps the most recent 500 notifications, each with the time it appeared and its kind (such as warning or error).
- Added: Uninstalled Plugins...The Health Check now names every plugin your configuration uses that is not installed on the device, with a link to each place that uses it.  It checks against the app list fetched from the device, which the new __Refresh App List__ button in the Health Check panel brings up to date, and until one has been fetched the report says the plugins were not checked rather than passing them.
- Added: The Fetch Applications dialog now lists each device's saved app list with a __Forget__ button beside it.  A phone that changes address is saved as a second device, so forgetting the old one stops apps you have since uninstalled from being offered in the pickers and counted as installed by the Health Check.
- Changed: 'Display Help' now describes the commands it had fallen behind on: Changes Since, Restore From History, Refactor, Run On Android, Add/Edit Properties, the Save To Android choices, Ask AI and Replace in the Find/Replace window, Export, and the Diagram's zoom, fold and Rebuild controls.
- Changed: The 'Fix Findings' button now sits beside 'Health Check' on the same row, since it acts on the findings that report produces.  Both buttons show their icon above the label so each label fits on one line.
- Changed: AutoTools, AutoInput, Join and Home Assistant actions and conditions now show their settings in the Map as labelled values, rather than as a line of raw JSON or number codes, and without repeating what the plugin's own summary already says.  The Task and Profile editors also show what a plugin is set up to do in its read-only settings box, which used to be blank.
- Changed: Reports, view exports, standalone exports and the Map/Diagram files are now all written to one folder -- a 'MapTasker' folder in your Documents by default -- instead of whichever folder MapTasker was started from.  Choose a different one with the new __Output Folder__ setting in the settings drawer (or '-outdir' on the command line), and each "saved as" message now shows the full path.
- Removed: 'claude-3-5-haiku-latest' AI model is no longer offered, because Anthropic has retired it and every request to it failed.
- Fixed: The logo and screenshots on the MapTasker page at GitHub display again.  The images had dropped out of the repository, so every one of them showed as a broken image.
- Fixed: When the chosen AI model turns out not to support chat, AI analysis is now switched off as intended.  The setting was misspelled at that point, so the switch-off was stored where nothing read it.
- Fixed: The runtime settings listed at the top of the Map now show the values of 'AI Model Extended List', 'Close Tabs on Exit' and 'Open View In New Window' instead of 'Error...not found!'.
- Fixed: The Map no longer shrinks everything that follows a TaskerNet description or Task label that leaves small text or a table unclosed.  Whatever the author left open is now closed inside the description's box, so the rest of the Map keeps its normal font size and layout.
- Fixed: 'Analyze' with a current Claude model (such as Claude Fable 5 or Claude Opus 5) now returns the analysis instead of an error, and long analyses are no longer cut short.  The Find dialog's 'Ask' also leaves Claude room to finish its answer, so it no longer fails with 'did not reply with a search' on larger configurations.
- Fixed: The 'Extended' checkbox on the AI Analysis panel now ticks as soon as it is clicked, and the rest of the window stays usable while the extended list of models is fetched.  The window used to freeze for several seconds with the box still unticked, so it looked as if it could not be checked, and a second click switched it back off.
- Fixed: 'Run Analysis' now sends the AI model the Project, Profile, Task or Scene you selected.  It was sending only the prompt, so the model replied that no Tasker data had come through.
- Fixed: A global variable read only by a JavaScriptlet, through global('Name'), is no longer reported as never read, and one set only through setGlobal() is no longer reported as never set.  The Variables report now also lists a script as a place a variable is read or set.
- Fixed: Claude Fable 5.1 in the AI model list now works.  It was listed as 'claude-fable-5.1' rather than 'claude-fable-5-1', a name Anthropic does not recognize, so every analysis with it failed.
- Fixed: Switching between the default and extended AI model lists no longer blanks the model you had chosen, as long as that model is in the new list.
- Fixed: The 'Prompt:' line on the AI Analysis tab shows the current prompt again, instead of an empty '' that also kept 'Run Analysis' red.  A blank prompt saved in your settings now falls back to the default, and 'Change Prompt' no longer accepts an empty one.
- Fixed: Starting MapTasker with the 'Extended' AI model list saved as on no longer installs the OpenAI and Google AI packages and contacts every AI provider before you have asked for AI at all.  The extended list is now fetched only when you tick the box yourself.
- Fixed: A network problem while fetching the extended list of Gemini models, such as a dropped or blocked connection, no longer ends in a long error trace.  MapTasker notes the error and offers its built-in list of Gemini models instead.

## [14.0.5] 22-Sep-2026

- Added: The Profile Properties editor now has 'Restore Settings', 'Delete After Disable' and 'Run Exit Task On Startup', three settings Tasker keeps in a Profile's flags that MapTasker could neither show nor change.  All three also appear on a Profile's 'Properties...' line in the Map once they are set -- 'Restore Settings' only when it has been switched on, since Tasker leaves it off on every profile it creates.
- Changed: The Map view now appears immediately when nothing has changed since it was last built, instead of building the same Map again.  Closing it and opening it again, returning from the Diagram, and clicking a Health Check or Variable Cross-Reference finding are all instant, while any edit, or any change to a setting, builds the Map afresh as before.
- Changed: When the Map does have to be built, it is quicker than before -- around a third quicker for a large configuration once a session is under way.  The Map itself is unchanged, down to the last character.
- Changed: The Map no longer draws more than two blank lines in a row between its sections, and the box around a Task label or a TaskerNet description no longer adds blank lines of its own.  The Map view, the saved HTML file and the Map exports all get the same tighter spacing.
- Changed: The Map's HTML is now well formed, with every tag opened and closed where it belongs, so the saved file and its Markdown, JSON and PDF exports can be read by other tools rather than only displayed by a browser.  Nothing about how the Map looks has changed.
- Changed: A Project's 'Properties...' line now follows the Project's own line after a single blank line, the same as a Profile's and a Task's do.
- Changed: An Application condition in the Map now says when it matches running services rather than the foreground app it matches by default.  Nothing else in the Map showed which of the two a condition was asking about.
- Changed: The Scene preview now dims an element that Tasker keeps hidden until a Task makes it visible, rather than drawing it as though it were on screen.  Hovering any element also names its flags: whether it is fixed in place, sits behind the others, is visible, and whether it takes the initial focus.
- Changed: With '-debug' on, a Profile's line in the Map now spells out what its flags value means -- 'flags: 43 (Hide In Notification, Collapsed, Ignore Settings, Run Exit Task On Startup)' -- instead of showing the bare number.
- Removed: 'Limit Repeats' is gone from the Profile Properties editor, because Tasker has no such setting to write: limiting a Profile's repeats is done by giving 'Remaining Repeats' a count, and the checkbox was switching an unrelated setting on instead.
- Fixed: Ticking 'Show In Notification' or 'Enforce Task Order' in a Profile's Properties now changes that setting and nothing else.  The two were stored in each other's places, so switching one on told Tasker to ignore the Profile's task order, and the Map could report a Profile as kept out of the Running Profiles notification when its owner had never asked for that.
- Fixed: The hotlinks in 'Tasks With Too Many Actions' at the foot of the Map now reach the Task they name, including an unnamed one.  They pointed at the anchor the directory writes for a Task's name, which an unnamed Task never gets because the directory leaves unnamed items out; they now point at the Task itself, which also reaches the right one of two Tasks sharing a name.
- Fixed: A Project, Profile, Task or Scene whose name holds a '<', a '>' or a quotation mark -- 'System >> Say Response', or an unnamed Task named after an action such as 'If %new_val > %limit' or 'Anchor "NOTE: ..."' -- no longer breaks the Map from that point on.  The name was written into a hyperlink's target as it stood, where the bracket ended the tag early, so the rest of the name appeared on the page as text and everything below it was laid out wrongly; those hyperlinks also now reach the object they name.
- Fixed: The Map no longer nests a Scene's color inside itself once per element, which on a large configuration left the markup hundreds of levels deep by the middle of the Map and made the browser do that much more work for every line below it.  The colour still carries on exactly as it did over a Scene's elements and the Tasks they fire, and now stops when the Scene does.
- Fixed: The Map view now puts a large configuration on screen in a few seconds rather than leaving the window busy for the best part of a minute.  The whole Map was being handed to the browser as a single piece -- twenty megabytes of it for a large configuration -- so none of it could be shown until the browser had laid out all of it; it now arrives in pieces, and only the part being looked at is drawn.
- Fixed: Task actions in the Map are now indented by the block they are actually in.  An action whose label or Goto destination began with words like 'If' or 'End If' was counted as the start or end of a block, which shifted the actions around it in or out a level.
- Fixed: The directory now lists only what belongs to the single Project, Profile, Task or Scene you asked for.  Another Project's Profiles, Tasks and Scenes could previously appear in it, since the entries were never checked against the object selected.
- Fixed: The '-view_limit' command line option now takes a number of lines, and that limit is what the run uses: it seeds the 'View Limit' setting the Map is built to, and the pulldown shows it.  The option could not be given a value at all before, and naming it cut the Map down to a single line.
- Fixed: A directory entry in the Map is now plain text rather than a hotlink when the view limit has cut the item it points to out of the Map.  Clicking such an entry previously did nothing.
- Fixed: Speed up 'Display Help' results by only displaying the previous 5, rather than 10, change logs (history).
- Fixed: A Project's or a Profile's TaskerNet description is no longer shown twice in the Map.
- Fixed: The Map view no longer draws the blank lines that the saved HTML file does not.  It was showing the file's own line endings as blank lines, which is why a heading or a 'Properties...' line sat three or four blank lines below what came before it there while the same file looked right in a browser.
- Fixed: 'Upgrade To New Version' fails on Windows with a 'the process cannot access the file because it is being used by another process' error.
- Fixed: 'Upgrade To New Version' no longer crashes while saving the change log on Windows, and an upgrade that does not go through now reports what went wrong instead of announcing success and restarting the same version.
- Fixed: 'Upgrade To New Version' now always upgrades the copy of MapTasker you are running.  If you have 'uv' installed, it could previously upgrade a different Python environment, or none at all, when MapTasker was started from its own command rather than an activated environment.

## [14.0.4] 18-Sep-2026

- Added: A __Run On Android__ button in the Edit Task dialog and beside Edit Task/Add Task in the Specific Name tab runs the Task on your Android device, with optional %par1/%par2 values, and shows what it returned or why it failed.  You can test a Task straight from MapTasker, but it runs the version already on the device, so use 'Save To Android' first to test your edits.
- Added: __Put Helper Tasks in "MapTasker" Project__ button in the 'GET XML FROM ANDROID DEVICE' panel saves every helper Task that MapTasker uses as one Project, 'MapTasker.prj.xml', in /Tasker/projects for you to import in Tasker.  This project will not successfully import if prior MapTasker helper Tasks already exist in Tasker...you must delete them manually first.  Having the helper Tasks in the MapTasker Project allows you to delete them all, as you desire, by deleting this single Project.
- Added: __List Helper Tasks__ lists the MapTasker helper Tasks that are leftover from previous sessions in the Base project.  Because Tasker cannot delete Tasks remotely, this identifies those that must be removed before you can successfully import the MapTasker project created by the __Put Helper Tasks in "MapTasker" Project__ button.
- Changed: Ensure the use of the proper timezone in all date and time operations.
- Changed: All Tasker helper Tasks (i.e. named 'MapTasker ...') can now be collectively kept in the 'MapTasker' project.
- Fixed: Tasks and Profiles whose names contain characters such as $, (, + or ? (for example '$Taskaroo') were reported as missing from the Android device even when Tasker had them, because Tasker's HTTP server reads those names as search patterns.  MapTasker now asks Tasker directly for such names through a small helper Task, and 'Run On Android' runs those Tasks through another.
- Fixed: 'Save To Android' no longer reports a Task whose name contains characters such as $, (, + or ? (for example '$Taskaroo') as missing after saving it, which could import it a second time and then offer 'Open with'.  MapTasker now confirms such a Task with its object-list helper Task, because Tasker's HTTP server never lists those names.
- Fixed: Settings such as the selected Task and the Android TCP/IP address are now saved when MapTasker is stopped with Ctrl-C in the terminal, not only when it is closed with the Exit button.  A selected Task also no longer turns into its Profile when the window is reloaded, which had caused the wrong selection to be saved and restored next time.
- Fixed: An Android TCP/IP address entered in 'Run On Android' (or any other Android dialog) is no longer put back to the old one on exit when MapTasker is open in more than one browser tab.  The same applies to the other settings saved as soon as they change: the Save To Android checkboxes, the Health Check categories and the local XML folder.
- Fixed: A changed Android TCP/IP address or port is now kept even if you close the dialog or panel without running, fetching or saving anything.  It used to be kept only once something had used it, so changing the address and then clicking 'Close' lost the change.
- Fixed: Windows bug - picking a local XML file no longer fails with "No module named 'win32api'".  The file picker now lists your drives without needing the separate pywin32 package, and starts on the drive you are browsing.
- Fixed: Closing the 'import screen is open' notice before an Import Into Tasker finished no longer prints an 'element has been deleted but is still being used' warning with a stack trace in the terminal.

## [14.0.2-14.0.3] 17-Sep-2026

- Added: The Find tab of 'Find/Replace' can now take a question in plain words, such as "every Profile that fires on wifi at home", and have the AI model selected on the Analyze tab turn it into a search.  Only the values your configuration's pulldowns offer are sent to the model, never the configuration itself, and the search it writes is put into the boxes and run as if you had picked it, so the answer stays exact and anything it could not use is listed.
- Added: __Export__ in the Map and Diagram views which saves what the view shows saves the views in as a Markdown, JSON or PDF file in the current directory, so it can be read, shared or processed without MapTasker.  The PDF's text stays searchable and bookmarks every object, and the Diagram keeps its exact alignment in all three formats.
- Added: 'keyring' program  (installed automatically along with MapTasker) added to store and access passwords/API keys securely.
- Changed: The 'Text' box in 'Find/Replace' now also matches what a Profile's Event and State contexts are set to, such as the network a 'Wifi Connected' context waits for.  Choosing that trigger and typing the network's name now finds the Profiles that fire on it.
- Changed: Your AI API keys are now kept in your computer's own password store (the Keychain on macOS, Credential Manager on Windows, the Secret Service on Linux) instead of an unprotected file in the folder MapTasker was started from.  Keys saved by an earlier version are moved over automatically, and a computer with no password store keeps them in a file only your user account can read.
- Changed: The 'Replace this argument' pulldown on the Replace tab of 'Find/Replace' now shows each argument's position alongside its name, such as 'arg0 Text' and 'arg3 Title'.  This makes it easy to match an argument to the one Tasker's XML and the Map refer to.
- Changed: Plugin actions now name their last two arguments 'Timeout (Seconds)' and 'Structure Output (JSON, etc)' and treat them as a number and an on/off setting, matching how Tasker stores them.  As a result, the Map now shows a plugin action's timeout and Structure Output setting, which were previously left out, and the Task editor and 'Replace this argument' pulldown offer them under those names.
- Changed: Your Android device is now asked to approve MapTasker's connection once, and that approval serves 'Save To Android', 'Import Into Tasker' and fetches from the device alike for the rest of the session.  Before, saving a Task kept its approval separate from the others, so the device could ask again for an approval it had already given.
- Changed: MapTasker now starts at Display Detail Level 5 when there are no saved settings, the same level 'Reset Options' goes back to.  Before, a first run started at 4 while 'Reset Options' set 5, so resetting changed how much detail was shown.
- Changed: An action's chained 'If' conditions are now shown with parentheses that group them the way Tasker evaluates them, including the high-precedence And+ and Or+ joins.  Before, 'And2' and 'Or2' appeared as-is, and a mix of And and Or gave no hint that Tasker groups Or more tightly than And.
- Changed: Code optimization for better reliability.
- Removed: MapTasker no longer keeps the hidden '.MapTasker_Settings.pkl' file in its working folder, which never held any settings and, as a Python pickle file, could run code planted in it when loaded.  A leftover one is deleted, without being opened, the next time settings are saved.
- Fixed: The 'Find/Replace' panel that stays at the right of the screen after you click a match can now be scrolled.  The rest of the matches and the buttons below them were being cut off with no way to reach them.
- Fixed: Clearing an API key in 'Show/Edit API Key(s)' and selecting 'Ok' now removes the saved key.  Before, the cleared key came back the next time it was needed, and 'Cancel' did not undo the clear.
- Fixed: The window no longer freezes while 'Save To Android' or 'Import Into Tasker' checks the device and sends a Task, Profile, Project or Scene, or while a backup file picked on the device is checked.  Those requests can take many seconds, and every button, tab and message now keeps responding while they run.
- Fixed: Windows 11 bug - MapTasker no longer stops at startup with 'RuntimeError: There is no current event loop in thread 'MainThread'' when run with Python 3.14.
- Fixed: Tamil is now spelled correctly in the language list, where it appeared as 'Tamali'.  If you had chosen it, your saved choice carries over instead of reverting to English.
- Fixed: The daily check for a newer version of MapTasker no longer holds up the window while it waits for PyPI, and gives up after five seconds when PyPI does not answer.  The upgrade buttons appear as soon as the answer arrives.
- Fixed: 'Get XML From Android Device', 'Save To Android', 'Import Into Tasker' and 'Fetch Applications' now always open with the last TCP/IP address and port you entered, including in later sessions.  Before, the address was lost whenever a local XML file was loaded or MapTasker was closed without using 'Exit'.
- Fixed: 'Save To Android' and 'Import Into Tasker' no longer report "Could not check which Tasks Tasker already has: ... Connection error!" for a device that is working.
- Fixed: 'Save To Android', 'Import Into Tasker' and other requests to the Android device no longer fail at random with "Connection error!".  MapTasker was reusing connections that Tasker's HTTP server had already closed, and now opens a fresh one for every request.
- Fixed: The 'Report Issue' button no longer fails with "can only concatenate str (not "tuple") to str".
- Fixed: Backups written by newer Tasker versions (such as 6.7.6-beta), which leave out the spaces between XML attributes, no longer get rejected as 'Invalid XML' and now load normally.
- Fixed: Program error 'list index out of range' when loading a backup if an action has three or more 'If' conditions and Tasker saved their And/Or joins after the last condition.

## [14.0.1] 13-Sep-2026

### Added

- Added: The 'Health Check' report now ends with a 'Checks Not Run' section listing every category you unticked in the panel, grouped as the panel shows them.  A report that finds nothing can now be told apart from one that was never asked to look.
- Added: 'Save To Android' and 'Import Into Tasker' now ask Tasker which of the Project, Profiles, Tasks and Scenes being sent it already has, and list them, along with any that are new, in a prompt before anything is written.  Tasker only reports names, so matches are by name, and checking a Project runs a small 'MapTasker List Tasker Objects' Task on the device.
- Added: A 'Check IDs' option on every Save To Android panel has the device make a fresh backup first and warns when an ID being sent already belongs to a different Project, Profile or Task on the device, or when Tasker has the same object under a different ID.  Tasker can silently leave out an object whose ID is already taken, so this catches the case the name check cannot.
- Added: A 'Verify' option on 'Save to Android' validates the object that was saved.

### Changed

- Changed: The arrow beside each Project in the Diagram view is now larger and easier to see, so you can find it and click it to collapse or expand the Project.
- Changed: The 'Verify' and 'Check IDs' checkboxes on the Save To Android panels are now remembered between MapTasker sessions, so they no longer have to be ticked again each time MapTasker starts.

### Removed

- Removed: No removals

### Fixed

- Fixed: The 'Map / Diagram / Tree View Toolbar' link in the Command Reference wiki page's Contents now jumps to its section.  Any window name containing punctuation got a link that didn't match GitHub's anchor for that heading.
- Fixed: The 'Health Check' panel's group headings and category descriptions are now translated into every supported language instead of always appearing in English.  The 'Run' button, which had been translated as running on foot, now reads as running a check.
- Fixed: Importing Tasks to Tasker could fail due to an id conflict.
- Fixed: The Diagram view could incorrectly display too many calls to a Task.

## [14.0.0] 10-Sep-2026
- Added: A new 'Changes Since...' button reports what has changed in your configuration -- added, removed, renamed and edited -- over today, this week, this month, everything kept, or since a date you pick.  Every configuration you load is now kept, compressed, in a MapTasker_Timeline folder, so the older version is already there and there is no file to hunt for.
- Added: Four Home Assistant plugin actions are recognised -- Call Service, Set WebSocket Connection, Test Connection and send message back.  Each now shows its name and configuration instead of an unmapped code number.
- Added: Nine more Tasker plugin actions are recognised -- the AM series (Collect Pixel Colors, Create QR, Custom Keyboard Routine, Data Processor, Decoder QR, OpenVPN, Regex, Termux and UDP Client).
- Added: Tasker's 'Fingerprint Gesture' event is now recognised, so a profile using it shows the event by name instead of an unmapped code number.  It is flagged as deprecated, since Tasker no longer supports it.
- Added: 'Health Check' now also reports how your configuration will behave on the device, not just whether it holds together:

      - two Profiles watching the same trigger whose Tasks set the same thing opposite ways, 
      - a Profile whose conditions can never all be true, 
      - Tasks that poll in a loop, Profiles that keep a radio or sensor scanning or fire on a short timer, 
      - long-running Tasks left on Tasker's default collision handling, and actions that can block for ever because no timeout was set.  
      
      Every one of these is read from the file alone, so the report closes with a note saying they are questions to consider rather than faults to fix.
- Added: 'Health Check' now asks what to look for before it runs.  

      - Clicking it brings up a panel listing all 45 kinds of finding it can report -- grouped as broken references, unreachable and unused objects, naming, Task flow, variables, behaviour on the device, and secrets -- each ticked, with 'Run' to start it and 'Cancel' to think better of it, 'Select All' and 'Deselect All'. 
       
      - Your choices are saved the moment you make them, even if you then press 'Cancel', and unticking a whole group means that part of the scan is skipped rather than merely hidden, which makes the check noticeably quicker on a large configuration.
- Added: 'Health Check' now also lists what is in your configuration that is nobody else's business -
      
      - API keys, tokens, passwords, phone numbers, email addresses and the coordinates a location Profile watches -- wherever they sit, including a variable's stored value and Tasker's own preferences.
      
      - A new 'Redact secrets' tick-box on the Export button in Edit Project, Profile, Task and Scene then takes those same things out of the exported file and notes at the top of it what went, so a configuration can be posted on a forum or handed to somebody helping you.
- Changed: The Map view now says it is being built for as long as the build actually takes, instead of flashing a message that was gone a second later while the wait carried on.  The view's own window also opens with a progress line rather than sitting empty until the whole map has arrived.
- Changed: The build process used when there is a new version of Tasker has been drastically modified for efficiency and performance.
- Changed: Internal diagnostic messages are now kept to the log file instead of being printed to the terminal, so ordinary runs are much quieter.  Anything genuinely meant for you is still shown, and turning on debug brings the rest back.
- Changed: The maintainer utilities that were scattered across two top-level folders now sit together under 'tools', alongside a note saying what each one is for.  None of them is part of MapTasker itself, so it is now clear at a glance which files are the program and which are the workbench.
- Changed: Exporting a Project, Profile, Task or Scene now goes through one shared implementation rather than four near-identical copies.  The four had already begun to differ, and a fix to how a name becomes a filename or how a save to the device is verified had to be made four times to reach every export.
- Fixed: Actions and conditions that Tasker has deprecated are now marked as deprecated in the map.  The notice had been written but a pair of faults meant it could never actually appear.
- Fixed: 'Health Check' no longer raises three false alarms about Task flow: a 'Goto top/end of loop' written outside any 'For', which Tasker allows; an 'End If' or 'End For' nothing can reach, which is punctuation rather than a stranded action; and a 'Stop' that names another Task, which shuts that Task down and then carries straight on.  A 'Stop' naming the Task it is written in is still reported as ending it.
- Fixed: 'Health Check' no longer reports a Scene as unused when the only thing that shows it is a Screen Builder 'Show Scene v2' or a 'Test Scene' action.  Neither was recognised as naming a Scene, so a screen displayed every day was listed as one nothing displays -- and a 'Show Scene v2' still pointing at a Scene you have since renamed is now reported as the broken reference it is.
- Fixed: A plugin action now shows the settings it was configured with, not just the one-line summary the plugin writes of itself.  A PushBullet push, for instance, was shown without the account it sends from, so a 'Health Check' finding about that account pointed at an action with nothing visibly wrong.
- Fixed: A 'Health Check' finding about a Project, Profile or Task property -- a comment, or the value stored in a variable Tasker prompts for on import -- now takes you to that object's 'Properties' line in the Map rather than to the object's name, which can be several screens above it.
- Fixed: A 'Health Check' finding about something written in a TaskerNet description now says so and takes you to the description, rather than to the top of the Project, Profile or Task it belongs to.  The Map is built with TaskerNet information showing if it was switched off.
- Fixed: A 'Health Check' or 'Variable Xref' finding about a variable used in a Scene now names the element that uses it, and clicking it takes you to that element's own line in the Map rather than to the top of the Scene.  This works for both kinds of Scene: a Legacy element lands on its properties line, and a Screen Builder (V2) component on the very property that holds the variable.
- Fixed: An error while building the Map, Diagram or Task Flow view no longer shuts MapTasker down.  The window stays open and tells you what went wrong, so unsaved edits are no longer lost to a problem with one view.
- Fixed: A crash while the main window was being drawn now leaves the error on screen instead of killing the page that was about to display it.
- Fixed: Running MapTasker from a script or the command line now reports failure properly.  It previously signalled success no matter how the run had actually ended, so a wrapping script could not tell that anything had gone wrong.
- Fixed: Warnings such as 'Twisty disabled since the display level is not 3 or above' are no longer printed twice.
- Fixed: The installed package no longer carries stray files picked up from the development machine -- a Windows thumbnail cache and two leftover run-state files.  Nothing ever read them, but they shipped with every release.
- Fixed: The MIT licence is now included in the source distribution, which had until now been built without it.

## [13.1.1] 06-Sep-2026

- Added: 'Task Flow' -- control-flow analysis of a Task, as a report and as a flowchart.
- Added: 'Refactor' -- the structural moves that an 'Add', 'Edit' and 'Delete' cannot make.  
      > 'Extract Actions': Extract a series of a Task's actions into a Task of their own and leave a 'Perform Task' in their place;
      > 'Inline' a Task called via 'Perform Task' back into its caller; 
      > 'Move To A Project': Move a Task or Profile to another Project;
      > 'Duplicate' a Project, Profile, Task or Scene.
- Changed: The 'Buy Me A Coffee' logo now sits next to its button rather than above it, so the two read as a single item at the bottom of the settings panel.
- Changed: 'Search actions' in the Task editor now lists the actions whose name matches what you typed as a whole word at the top, rather than putting everything in alphabetical order.
- Fixed: The box drawn around a TaskerNet description or a Task label in the output HTML file now follows the color mode instead of always being light: dark in dark mode, light in light mode.
- Fixed: A bulk Replace no longer refuses to change a Project, Profile, Task or Scene that was added earlier in the same session, reporting it as no longer in the configuration.  A deleted object is now correctly refused instead.
- Fixed: Actions with an argument named 'Label' now display it. The 'Goto' action showed only its Type and Number, and 'Set Widget Label' showed only its Name, because the argument was mistaken for the action's own label note.
- Fixed: Editing a Task 'If' action 'value' (incorrectly) does not allow a variable name.
- Fixed: When a single Profile is selected, the Map view's Directory now lists that Profile's Tasks.  A Task was left out whenever Tasker's own Project Task list did not mention it, even though the Task was displayed in the Map above.
- Fixed: Installing MapTasker no longer changes how Python finds packages for everything else running in the same environment.  Starting it used to put two directories at the front of the import path for the whole interpreter, where they could quietly shadow another program's libraries.
- Fixed: MapTasker starts again on Python 3.11, the oldest version it supports.

## [13.1.0] 03-Sep-2026

- Added: 'Add/Edit Properties' in Add and Edit Project, Profile, Task and Legacy Scene.
- Added: A 'Verify' checkbox on all four 'Save To Android' panels (Task, Profile, Project and Scene), beneath the IP Address and Port. When ticked, the XML about to be sent is read back and compared before the device is contacted at all, and nothing is sent if anything changed on the way through -- you get a report naming the object and the value instead. 

      - Every object in the export is checked, including the Profiles, Scenes and Tasks bundled in that you never edited. It catches what the existing checks cannot: a value this program's own writer and reader disagree about, such as a carriage return inside a name, which is written as typed and read back as a newline.
      
      - The upload's 200 and its byte-for-byte readback both pass on that, because both compare the already-wrong bytes against themselves. Off by default; the setting is remembered for the rest of the session.
- Changed: All 'Properties' for a Tasker object are now consolidated in the same line in the Map view rather than in multiple separate lines.
- Changed: The Map view reports five more Profile properties -- Limit Repeats, Remaining Repeats, Delete On Zero Repeats, Enforce Task Order and Show In Notification -- each one only when it is set to something other than its default. They read through objprops, so the Map and the Properties editor cannot disagree about a label or about which <flags> bit holds what.
- Changed: A Legacy Scene's Geometry (its portrait/landscape size) is now shown in Scene Properties for every Property Type, not just for an Overlay.
- Changed: The Map view labels a Scene's key filter "Keys=" rather than "URL Match=" -- it is Tasker's slash-separated key list, not a URL -- and reports the Scene's "Home Tap" Task.
- Changed: Coding changes...

      - Removed the dependency on black. Code formatting is now done by ruff, which this project already configured for linting -- running both over the same files had them disagreeing about the same lines. Added ruff and pytest-cov as development dependencies; ruff was configured but had never actually been installed, so none of its checks had ever run.
      - ''uv.lock' is now tracked in the repository, so a checkout resolves exactly the same dependency versions everywhere rather than whatever is current at install time.
      - Added a continuous integration workflow. Every push and pull request now runs the test suite against Python 3.11, 3.12 and 3.13 with coverage reporting, lints and format-checks the code with ruff, and builds the source distribution and wheel. None of this was running automatically before.
- Fixed: "What's New" text in popup window is not being formatted correctly.
- Fixed: The single profile name is not necessarily appearing in the GUI pulldown list at startup. 

## [13.0.3] 31-Aug-2026

- Added: Task actions and Profile conditions that take an __Application__ or an __icon__ can now be added and edited.  

      These were previously refused outright because MapTasker had no list of either -- 17 Task actions and 5 Profile Events in all, among them 'Launch App', 'Kill App', 'Browse URL', 'Media Control', 'Notify' and 'Set Tasker Icon'.
  - The list is built from the configuration you have loaded: every Application and icon named anywhere in it, with its package, label and activity class.  Nothing is fetched and nothing extra has to be installed.
  - __'App not listed?'__ in either Application picker -- and beside the message 'No Applications were found in the loaded configuration to choose from' in the Add Action picker, where there is no picker to open yet -- fetches the full list of installed applications from your Android device.  MapTasker installs a small Task named 'MapTasker Get Apps v2' on the device, runs it, and reads the answer back; the result is remembered per device in 'MapTasker_Apps.json' so it is there next time.  Tasker asks you to authorize the connection on the device, and the fetch waits for you to accept; after that allow 30 seconds or more, longer on a device with several hundred applications, because each application's name is looked up individually -- which is what makes every name the right one.  The dialog says both, before you start it and again while it runs.  Requires Tasker 6.2 or higher with the 'HTTP Server Example' project running -- the same requirement 'Save to Android' has.  Where the two sources disagree about an application's name or activity, the one from your own configuration wins.
  - Each such argument gets a 'Pick' button beside it.  An Application argument can name several apps at once, so its picker ticks as many as you like; an icon argument takes one.
  - The Profile 'Application' condition's Package / Label / Class fields get the same button, and one pick fills all three.
  - An Application can be a __Tasker variable__ rather than an installed app.  Both Application pickers have an 'Or a Tasker variable:' box for it -- anything starting with '%'.  In an action argument the variable joins whatever else is ticked; in the Profile 'Application' condition it fills the Package and Label fields and leaves the Class empty, which is what Tasker itself writes for one.
  - The field itself is still typed into, and what you type is what is saved -- and an icon from an icon pack has to be named by hand, since those names live inside the pack.
  
- Added: Import Projects/Profiles/Tasks/Scenes directly into Tasker via the 'Edit (object) > Save To Android > 'Import Into Tasker' buttons.  It uses Android's 'Open with...' feature, requiring a firsttime 'Tasker' app selection.
- Added: All new command language translations have been added.
- Added: A command reference has been added to the [wiki](https://github.com/mctinker/Map-Tasker/wiki/Command-Reference).
- Added: Additional command tooltips have been added to the GUI.
- Added: Prompt to optionally fetch the system icons from the Android device when editing Task actions involving an icon.
- Changed: 'List XML Files' no longer needs the 'MapTasker List' Tasker profile.  Listing the XML files on an Android device previously required finding that profile on TaskerNet, importing it by hand, and leaving it enabled -- and when it was missing, the attempt failed with a timeout that named no cause.  MapTasker now installs a small Task named 'MapTasker List Files v1' on the device to do the listing, the same way 'App not listed?' installs one to fetch your applications, and leaves it there for next time.  Nothing has to be imported by hand.
  - The 'HTTP Server Example' project running on the device is now the only setup step.  Tasker 6.2 or higher is required, and Tasker will ask you to authorize the connection the first time, exactly as 'Save to Android' does.
  - The old profile hardcoded port 1821 in its trigger, so a device whose server ran on any other port could not use 'List XML Files' at all.  The helper Task has no such limitation.
  - A file name containing a comma -- 'Bonza, Jigsaw.prj.xml' -- is now listed correctly.  The old route joined the paths it returned with commas, so such a file arrived split in two.
  - The connection check sitting in front of every Android button was itself a request to that profile's route, so it failed for anyone who had the server running but had never imported the profile.  It now checks the server directly.
  - If you still have the 'MapTasker List' profile in Tasker, nothing uses it any more and it can be deleted.
- Changed: fetching a single-object export -- the '.prj'/'.prf'/'.tsk'/'.scn' files Tasker writes when you export one Project, Profile, Task or Scene -- now selects that object as the specific Project/Profile/Task/Scene automatically.
- Changed: 'Find/Replace': clicking a result row, or a row in a Replace preview, no longer closes the dialog.  It moves to the right side of the screen and stays there while the Map (or Diagram) shows what the row points at, so a list of places can be walked one at a time without pressing 'Find/Replace' again for each one.
- Changed: Help content that appears in a popup panel has been converted to markdown.
- Removed: 'List XML Files' no longer needs the 'MapTasker List' Tasker profile to be installed for this to work.
- Fixed: 'Reset Settings' does nothing and causes a program error.
- Fixed: Application packages, such as 'com.samsung.browser.health', 'package' and 'app' name sare being incorrectly reported as 'Class:' in the Map view.
- Fixed: An icon argument in a Task is not displaying properly in the Map view.
- Fixed: The help text is not being translated to the selected language.
- Fixed: 'Show in Notification' Task property is not appearing in the Map view.

## [13.0.2] 26-Aug-2026

- Added: The Diagram view is now __interactive__:
  - Click any Project, Profile, Task or Scene name to be taken straight to it into the Map view.
  - Shift-click a Task to light up the whole chain of calls it takes part in: everything it calls, everything that calls it, and every arrow between them.  The rest of the diagram greys out so the chain stands on its own.  Esc puts it back.
  - Click the ▾ beside a Project to collapse it down to its box, and the ▸ to bring it back.  'Collapse All' and 'Expand All' are on the Diagram toolbar.
  - Right-click any name for the rest: collapse its Project, show only that Project, or follow its call chain.
  - Zoom with the toolbar buttons or with Ctrl (⌘) and the scroll wheel.
- Added: A 'Find...' result or a report finding taken to the Diagram now lands on the object's own name rather than on as much of the line as happened to fit.
- Added 'Find > **Replace**' function, to replace a Task action/argument with another, a Profile condition with a different condition, or a variable with another.
  - Replacing a Profile condition swaps the whole condition -- a Time for a Day, a State for an Event, one Event code for another -- everywhere it appears.  The preview says what each Profile watches for now and what it would watch for afterwards, and a Profile that already has a condition of the kind being put in is listed as one that cannot be changed rather than given a second one.
- Changed: Clicking a line number in the Search results now goes straight to the match rather than scrolling to it, which on a large Map meant a long animated slide before it landed.
- Changed: Moved 'Buy Me A Coffee' to the main screen from the 'Debug' tab.
- Changed: Removed dependencies on deep-translator and beautifulsoup.
- Changed: Cleaned up the changelog that displays.
- Fixed: Shift-clicking a Task name in the Diagram no longer leaves part of the window highlighted in blue.
- Fixed: A 'Find...' result now goes straight to the target rather than animating/scrolling it's way to it.
- Fixed: Clicking a hotlink in the Diagram is not changing focus to the Map if the Map is already present.
- Fixed: The 'Clear' button does not clear Map views spawned by hotlinks in the Diagram view.
- Fixed: The Diagram interactive hotlinks are not relevant if another single Tasker object is subsequently selected.  The Diagram hotlinks now pull up the relevant Map view.

## [13.0.1] 23-Aug-2026

### Added

- Added: 'Find':  A new structured "Find..." tool on the Map and Diagram toolbars queries your XML configuration directly to display clickable, project-grouped lists of tasks, profiles, apps, or scenes based on dropdown combinations of active items and counts. Because it reads the underlying XML rather than screen text, its results remain accurate regardless of view settings, detail levels, or project selections.
- Added: A 'Find...' result clicked in the Diagram view now lands on the exact object in the Diagram, the way one clicked in the Map lands on the exact line there.
- Added: 'Undo' and 'Redo' in the new 'Editing' section of the main window.
- Added: 'Edit History' button, listing every change made to the loaded XML this session, newest first.
- Added: When exporting a Project, Profile, Task, or Scene locally, or saving one to the Android device — the old version is copied into a MapTasker_Backups folder first if it aslready exists, so that an overwrite never loses what was already there. That folder sits beside the file for a local save and in the current directory for an Android one, the post-save message tells you where the copy landed, and the ten most recent copies of any given file are retained.

### Changed

- Changed: Updated the README and associated sample images.
- Changed: Only display dthe 'Add' and 'Edit' buttons for the specific single Tasker object selected.
- Changed: Moved the 'Undo', 'Redo', and 'Edit History' buttons to the container with the 'Add' and 'Edit' buttons.
- Changed: Updated the help ('Display Help' button) to include the recently added commands/functions.

### Fixed

- Fixed: Deleting a Task, Profile or Scene and then using 'Save to Current File' wrote the deleted item back into the saved file, so it reappeared when that file was loaded.  Nothing indicated the delete had not taken.  Deletes are now written out correctly.
- Fixed: Hotlinks in the Health Check and Variable Xref are not working on Windows 11.
- Fixed: Possible program error on exit on Windows 11.
## [13.0.0] 20-Aug-2026

- Added: Edit Scene Drag and Drop in Preview - Version 2 Scene element(s) up-and-down the tree view, and Legacy Scene element(s) move x-and-y coordinates.
- Added: Edit Scene 'Text' - Missing arguments have been added to provide full edit-text argument support.
- Added: Scene Version 2 Preview now gets a bounding box around the defined elements to reflect the scene dimensions.
- Added: Edit Scene Version 2 'Apply when' (on every modifier of every element) now offers the 'Select Variable' picker, the same one the other variable-backed fields use.
- Added: 'Health Check' - a new button in the 'Display Views' section scans the loaded XML and reports what is broken or dead in it.
- Added: 'Compare Files' - a new button in the 'Display Views' section compares another XML file against the loaded one and reports what was added, removed, renamed and changed.
- Added: 'Variable Xref' - a new command to provide an in-depth cross-reference analysis of all the variables in the XML configuration.

- Added: 'Disable/Enable' toggle switch when Editing a Project.
- Changed: Version 2 Scene 'type' field (e.g. 'type: Text') in the Map view is merged in with it's arguments.  It's arguments are now indented in the Map view.
- Fixed: Added missing text translations
- Fixed: 'Open View in New Window' checkbox, when unchecked, only reuses the window if for the same object.  Fixed so that it reuses the same (Diagram or Map view) window regardless, if unchecked.
- Fixed: Disabled Projects are not identified as such in the Map view.

## [12.1.2] 13-Aug-2026

- Added: Editing a Version 2 Scene 'Text' element now includes 'Enabled', 'Content Format', and 'Link color' settings.
- Added: The Version 2 Scene 'Weight' modifier is now selected from named font weights ('Thin' through 'Black'), 'Dynamic', or 'Select Variable' instead of being typed as a number.
- Added: Eight Version 2 Scene modifiers ('Shadow', 'Scale', 'Rotate', 'Offset', 'Blur', 'FillHeight', 'HorizontalScroll', 'Clickable') can now be added and edited by name, and all modifiers now accept an 'Apply when' condition. Additionally, 'Size', 'SizeIn', 'Fill Width', and 'Fill Size' gained new specific framing options.
- Added: Version 2 Scene 'Icon' arguments can now be selected directly from a Material icons grid.
- Added: Version 2 Scene colour arguments can now be mapped directly to Material color roles.
- Changed: All Scene colour arguments now feature a unified colour picker and swatch system. Legacy `#AARRGGBB` values are automatically converted to preserve transparency settings seamlessly.
- Changed: Version 2 'Text', 'Button', and 'IconButton' elements without a 'Tree label' are now identified by their visible content or plain text instead of generic IDs. HTML-formatted elements automatically strip markup tags in these label views.
- Changed: The Scene preview now visually renders most Version 2 modifiers, fractions, and text font weights in real time. Only 'WindowDrag' remains unrendered due to its interactive nature.
- Changed: HTML-formatted Version 2 'Text' elements now preview as rendered text with clickable links styled in the designated 'Link color'. This applies to standard `<a>` tags as well as auto-detected URLs and email addresses.
- Fixed: Resolved an issue where Version 2 Scene icons using the `symbol:` prefix or local app icons rendered as blank in the preview. Missing app icons now display an informative stand-in label.
- Fixed: Startup-related messages no longer bypass the configured 'Notification Duration' setting.
- Fixed: Resolved a bug where manually typed X, Y, Width, or Height values for Legacy Scene elements reverted upon switching selection.

## [12.1.0-12.1.1] 12-Aug-2026

- Added: Add/Edit a Scene - Support for Legacy and Version 2 (designer with 4 available basic templates) Scenes
- Added: Scene 'Preview' button, while editing a Scene, provides a visual preview of the Scene's appearance.
- Added: Notification Duration can not be set in the GUI.
- Changed: The Diagram view now displays as much of the diagram as the 'View Limit' allows, and says how much was left off, rather than refusing to display anything at all.  This is what the Map view has always done.
- Changed: The 'Get XML from Android Device' timeout message now points at the 'HTTP Server Example' Project rather than the 'MapTasker List' Profile.
- Changed: Updated the list of current Ai models.
- Fixed: An EditText element that allowed exactly two characters was drawn as though its text were HTML - tags stripped and an 'HTML' badge in the corner.  'Maximum Characters' is the eighth argument on an EditText element and 'Text Format' is the eighth on a Text element, and the Preview was reading the one as the other.
- Fixed: A Project/Profile/Task variable, or a global variable, holding a whole HTML document - a Scene V2 WebView's page, for instance - had that document written into the map as live markup rather than as the value's text.  Its `<style>` then restyled the map itself and its `<script>` ran there, which collapsed the entire Map view to a blank page.  Variable names, prompts, values, display names and exported values are now escaped, so the value shows as the text it is.
- Fixed: An image in a TaskerNet description was shown as the literal text of its `<img>` tag, and no picture, whenever the Map view had to build its content itself rather than from the generated MapTasker.html.  Images - along with `<figure>`, `<figcaption>`, `<code>`, `<pre>`, `<blockquote>`, `<big>`, `<small>`, `<font>`, `<mark>`, `<sub>` and `<sup>` - now render there as they do everywhere else.
- Fixed: An image whose address or alt text contained a double quote or an ampersand produced a malformed `<img>` tag, which for the address meant the browser was handed a truncated URL and no image appeared.  Both are now escaped, and an `<img>` asking for a scheme we won't load (e.g. `javascript:`) is dropped rather than passed to the browser.
- Fixed: A TaskerNet description carrying a `<style>` block printed the stylesheet itself as text, under 'Style tag details......'.  The rules are now matched against the description's own elements and used to color, bold, italicize and underline its text, the same way an inline 'style=' attribute already was, and the stylesheet is no longer shown.
- Fixed: Clicking outside an Add/Edit panel - or pressing Esc - closed it and silently discarded everything typed into it.  Every panel that holds your work or asks you to decide something now leaves on a button and nothing else: Add/Edit Project, Profile, Task and Scene, the Add Element and Scene template pickers, Rename, the Delete and Overwrite confirmations, every Save To Android prompt, the Ai prompt and the Api Key panels.  Cancel still discards - the difference is that it is now something you chose.  Read-only popups (messages, search results, the colour picker) still dismiss with a click as before.
- Fixed: The 'Jump' buttons in the Diagram view jump to the middle column of the view rather than the beginning column. 
- Fixed: Dark/Light Mode is incorrect on Windows 11, and incorrect for the Tree view on the MAC.
- Fixed: The 'Dark Mode' switch is on when the window opens in light mode, making the first click on it appear to do nothing.
- Fixed: The Dark/Light Mode setting is not saved and restored along with the rest of your settings.
- Fixed: The Display Detail Level is written to the settings file as text ("5") rather than as a number (5).
- Fixed: Program error doing AI Analysis with Ollama model if Ollama is not yet installed, since it doesn't start the server once it gets installed. 
- Fixed: The Ai model pulldown doesn't start the Ollama server either, and falls back to the built-in model list without saying why.
- Fixed: The Ai model pulldown doesn't mark your installed Ollama models as '(installed)' unless the built-in list happens to spell the model's tag the same way, and leaves out installed models it doesn't know about altogether.
- Fixed: The 'Bottom' button scrolls to the end of the Map/Diagram/Misc views with the last line still below the bottom of the window.
## [12.0.2] 05-Aug-2026

- Added: Search results are now cached for faster repeat searchs in the Map and Diagram views.
- Changed: Set as current directory if a different directory is selected from the 'Get Locxal XML File'.
- Fixed: Numerous GUI text translations are missing.
- Fixed: <section> and <span> html tags are not recognized in TaskerNet descriptions.
- Fixed: Cleaned up some formatting issues of TaskerNet descriptions.
- Fixed: An intermittent program error can occur when switching languages.
- Fixed: Switching language causes the wrong or no tab to be displayed.
- Fixed: Search for a text string in the Map and Diagram view only finds the first match per line rather than all of the matches.
- Fixed: Embedded images in TaskerNet descriptions are not displaying and an error message '...not found' prints out.

## [12.0.1] 31-Jul-2026

- Added: Display a single Scene.  A single Scene can also be fed to the Ai analysis.
- Added: Displaying the Map view in an additional tab beyond the first one is now an option: 'Open View in New Window'
- Added: Proportional as well as monospaced fonts are now selectable.
- Changed: A single Scene forces a minimum display detail level of 3, since the Scene's elements are not displayed below that level.
- Changed: Updated the README file to reflect the recent enhancements.
- Changed: Removed dependency on Tkinter and webcolors.
- Changed: The 'Specific Name' tab has been reorganized so buttons are adjacent.
- Changed: Help information and the README file have been updated based on changes.
- Fixed: The Scene tooltip's "Project:" line could name the wrong Project when one Scene's name was a substring of another's (e.g. 'Main' matching the Project that owns 'MainMenu').
- Fixed: A single Profile or Project that was not found reported itself as a missing 'Task' in the error message.
- Fixed: TaskerNet descriptions with html hotlinks are not 'hot'.
- Fixed: 'Add/Edit': An additional 144 Task actions and 56 Event/State conditions are now supported.
- Fixed: Getting the error 'No Task found!!!' printed in the console when selecting an unnamed Task to display.
- Fixed: The selected font is not used when rendering the Map and Diagram views.
- Fixed: Port 8080 bind error with 'prot already in use' message.
- Fixed: Multiple instances clobbers the saved settings file.
- Fixed: Map view heading incorrectly says 'AI Analysis Results'.

## [12.0.0] 28-Jul-2026  MAJOR UPDATE >>> EDIT FUNCTIONS

- Added: Add Project/Profile/Task and Edit Project/Profile/Task
- Added: Save Project/Profile/Task to Android, to the current file, or Export as a file to local drive.

- Added: 'Add/Edit Project' functions are now available.
- Added: Add/Edit Task: All actions edited or added can now include a label.
- Added: Add/Edit Task: 'If' action logic enhanced to include 'End If' and 'Else, End If' options.
- Added: Add/Edit Task: Action indentation within 'If' 'End If' actions.
- Added: Add/Edit Task: If statement validation before saving the Task.
- Added: Add/Edit Task: Add an 'If' checkbox to all Task actions to set a condition for that action.
- Added: Add/Edit Task: Added 'Continue Task After Error' to those Tasks that can fail.
- Added: Add/Edit Task: 'Perform Task' action now optionally allows for the selection of the Task name from a list of all Tasks.
- Added: Add/Edit Task: 'Delete Task' and 'Rename' have been added to the Edit Task panel.
- Added: Add/Edit Profile: 'Rename' has been added to the Edit Profile panel.
- Added: Searching for a string will highlight the selected match in a different color from the other matching strings.
- Changed: The most recent Task action added is highlighted to distinquish it from all of the other actions.
- Changed: The current Task action being added now prompts for the arguments immeidately.
- Changed: 'Save Single Task' button renamed to 'Export Task', and 'Save Single Profile' to 'Export Profile'.
- Changed: 'Save to Android' now saves the Project/Profile only to /Tasker/projects and /Tasker/projects, respectfully, on the Android device, since these can't be directly inserted into Tasker.
- Changed: The 'Top' and 'Bottom' button now resets the display to column one regardless of the scroll position.
- Changed: The 'Clear' view button now closes all open Map and Diagram views/tabs. 
- Fixed: Links in TaskerNet descriptions (and Task action labels) were not identifiable as hotlinks in the Map view, and now open in a new browser tab.
- Fixed: Error 'The client this element belongs to has been deleted.' when setting a color after clearing the view.
- Fixed: Error displayed: 'Error: Trying to validate "{task_name}" Task but it was not found in {current file}! All Projects, Profiles and Tasks will be displayed.'
- Fixed: 'Save to Android' could often fail.
- Fixed: State conditions are displaying without a space between it and its parameters in the Map view.
- Fixed: Task (names) with too many actions hotlinks do not work in the Map view.
- Fixed: Version 2 Scene JSON data is being double-spaced rather than single-spaced in the Map view.
- Fixed: The GUI icons are not appearing: coffee cup, language flag, etc.
- Fixed: The seleceted language name does not appear in the GUI.
- Fixed: Changing some colors did not change the output displayed colors (e.g. for Tasks).
- Fixed: Directory entries in the Map view are incorrectly taking on the color of Profiles
- Fixed: 'Upgrade to Latest Version' button causes a program error and the upgrade does not occur.
- Fixed: Program error 'tomli failure' in getputer when selecting 'Upgrade to New Release' button.
- Fixed: Saved file in settings is not reloaded properly on startup.
- Fixed: Single Project/Profile/Task saved setting is not properly restored on startup.

## [11.0.1-11.0.2] 15-Jul-2026

- Added: 'Profiles Per Line' option has been added back into the Diagram view. 
- Changed: Code related to the old desktop-specific functions has been removed.


## [11.0.0] 15-Jul-2026
926456

- Added: Tasker version 6.7.6-beta is supported.
- Changed: GUI support via web browser interface (only), removes reliance on desktop.
- Changed: Message window has been replaced with 5-second message popups.
- Changed: Batch mode and all associated runtime options are removed.  The GUI mode is all that is now supported.
- Changed: 'Display Configuration Outline', 'Run and Exit', and 'Run' buttons have been removed from the GUI since they are no longer relevant.
- Changed: Support for Python version 10 and older is dropped.

## [10.2.7] 09-Jun-2026

- Added: Tasker version 6.7.4-beta is supported.
- Changed: Updated the AI list of available models.
- Changed: Optimized the 'Diagram' view performance.
- Changed: Only check for a new version of MapTasker once a day for improved startup performance.
- Fixed: The Task name for tasks with too many actions is displayed too large in the Map view.
- Fixed: 'Upgrade to New Version' button from previous language remains in GUI when changing language.
- Fixed: Some unnamed Tasks are missing from the directory in tha Map view.
- Fixed: GLobal variable values are incorrectly displaying as '/td>"

## [10.2.6] 29-Apr-2026

- Added: Tasker version '6.7.3-beta Screen V2 Update' is supported.
- Fixed: The auto-update feature does not work if 'uv' is installed rather than pip.
- Fixed: Highlighting in Profile name results in a Map view directory entry hotlink that fails.
- Fixed: Changing the Appearance in the GUI is not working.
- Fixed: Directory entries and hover-info font sizes are too small on Windows.

## [10.2.5] 15-Apr-2026

- Changed: THe 'Extended' model list option is no longer saved across sessions, so that AI-related modules can still be dynamically loaded only when needed.
- Fixed: Task name for 'Task with too many actions' in Map view is in bold by mistake.
- Fixed: Dynamic module loading doesn't work if 'pip' is only available via 'uv'.
- Fixed: Changing the language causes the AI model pulldown list to be updated twice rather than just once.
- Fixed: Inline youtube/dropbox videos are enabled.
- Fixed: Search hits in the Map and Diagram views don't completely highlight the full matching string.
- Fixed: Program error in guiwins.py when clicking on a connection in the Diagram view in a language other than English.
- Fixed: Program error in userintr.py when selecting the "Clear" from the Diagram view.

## [10.2.3-10.2.4] 07-Apr-2026

- Added: Tasker version 6.7.1-beta (Scenes V2) is now supported.
- Changed: Changed internal build process from poetry to uv.
- Changed: Inline videos are now disabled and are replaced with the video via your web browser for better performance.
- Fixed: Hovering over 'Properties...' statement in the Map view causes a program error in guiutils.py.
- Fixed: The Map view directory font size is too large.

## [10.2.0-10.2.2] 30-Mar-2026

- Changed: Large modules (AI and video related) are now dynamically loaded when/if needed rather than getting installed by default.  This potentially saves ~300MBs in storage space.
To take full advantage of this, it is best to completely uninstall MapTasker and then reinstall it.  If using a virtual environment,
delete it completely and re-create it, and then reinstall MapTasker.
- Fixed: OpenAI's 'o4-mini' model is incorrectly listed as '04-mini'.
- Fixed: Tasker Project/Profile/Task is not found when selecting the 'Run Analysis' button even though it exists.
- Fixed: Regardless of the AI model selected, OpenAI is unnecessarily being loaded.
- Fixed: Unnamed Task directory hotlink entries do not work in the Map view if using a language other than English.
- Fixed: Hotlinks in TaskerNet descriptions are broken.  The text appears twice and the link doesn't work.

## [10.1.0] 15-Mar-2026

- Added: Tasker 6.7.0-beta with Scene V2 is supported.
- Fixed: The Map and Diagram view title translations are missing.
- Fixed: Unnamed Tasks are not appearing in the Directory if 'List Unnamed Items' is selected.
- Fixed: A program error can occur in guiwin2.py if displaying the Diagram view in a language other than English.
- Fixed: Program error in guiwins.py when changing language in the GUI.

## [10.0.8] 02-Mar-2026

- Fixed: Some GUI text translations are missing.
- Fixed: Changing colors in the GUI with a language other than English causes a program error.
- Fixed: Program error in guiutil2.py .
- Fixed: Hover text fails if the language is traditional or simplified Chinese.
- Fixed: AI Analysis hangs if using a language other than English.

## [10.0.7] 20-Feb-2026

- Added: Tasker version 6.6.18 fully supported.
- Changed: Updated AI model list.
- Fixed: 'Next' and 'Prev' buttons are not functioning properly in the Map and Diagram views.
- Fixed: The buttons and labels in the Map and Diagram views are not being translated with a change in language.

## [10.0.6] 08-Feb-2026

- Added: Multilingual support in Map view.
- Changed: The 'Next' and 'Previous' buttons now keep the next or previous item in the middle of the view.
- Fixed: Task action limit gets reset to 100 in the GUI when changing to another language.
- Fixed: Clicking on a Task, in the Map view, inadvertently jumps to the 'Launcher Task' line if there is one rather than to the Task.
- Fixed: If highlighting Tasker objects (e.g. selecting 'Bold') in the Map view, then hotlinks to Tasker objects would result in the error message 'Could not find ...'.
- Fixed: The Diagram view boxes for 'No Profile' tasks are not the proper length if the language is other than English.

## [10.0.5] 29-Jan-2026

- Fixed: Some Tasks may not appear in the Map view when displaying TaskerNet descriptions.
- Fixed: The Map view (directory) ability to go up one level is not displaying.

## [10.0.3-10.0.4] 27-Jan-2026

- Added: Additional plugins are now recognized: AutoBarCode, ADB Shell, Watchmaker, TouchTask, Blockada, Sleep as Android, FolderSync, Pushbullet, AutoMail
- Added: Language translations added to the Diagram view.
- Changed: Code optimization
- Changed: AI Gemini models '2.0 Flash 'and '2.0 Flash Lite' have been removed by Google and are no longer supported.
- Fixed: If using for the first time, the initial prompt to select the XML file can be hidden by other windows.
- Fixed: Tasks are not properly identified as 'Entry' or 'Exit' tasks.
- Fixed: The "Search" button in the Map and Diagram views is not being translated to German.
- Fixed: Translation is missing for some text strings in the GUI.
- Fixed: Buttons in the Map and Diagram views are overlapping each other for certain languages other than English.
- Fixed: Program error in Diagram view.
- Fixed: Program error when setting the view limit with a language other than English.
- Fixed: Changing language sets all of the selected Projects/Profiles/Tasks to 'None' in the pulldown menus even though a single item may have been selected.
- Fixed: The GUI single item selection section of labels is overlaid when changing language.
- Fixed: The tab names in the GUI are note getting translated.
- Fixed: Multiple rows of Scenes in the Diagram view are mis-aligned and in the wrong color.

## [10.0.2] 19-Dec-2025

- Added: 23 additional languages are now supported. English is always at the top of the selection list.
- Added: The country flag is displayed for each language selection.
- Changed: Restructured GUI code to optimize performance.
- Fixed: Language header incorrectly displays if displaying help in a language other than English.
- Fixed: Some buttons get overlaid if the language is changed.
- Fixed: Non-functional 'tts' Gemini models are incorrectly listed in the extended AI model list.
- Fixed: Non-functional 'codex' OpenAI models are incorrectly listed in the extended AI model list.

## [10.0.0-10.0.1] 15-Dec-2025

- Added: GUI Multilingual support for: French, German, Hindi, Japanese, Korean, Simplified and Traditional Chinese, Spanish, Portuguese, and Russian.
- Changed: Code optimizations
- Fixed: Program error when clicking on the GUI 'Report an Issue' button.

## [9.1.1-9.1.3] 30-Nov-2025

- Changed: Performance tuning.
- Changed: Video hotlinks are temporarily not supported on Windows due to failing dependency on 'opencv-python'.
- Fixed: Possible program loop if displaying 'TaskerNet Info'.
- Fixed: Minor display error in certain TaskerNet Info hotlinks.
- Fixed: Version 9.1.0 fails to install on Windows due to a problem with the dependency on 'opencv-python'.

## [9.1.0] 20-Nov-2025

- Added: Video playback support has been added to TaskerNet descriptions and labels (Youtube via ffmpeg, and Dropbox).
- Added: 'ffmpeg' installation details have been included in the 'Caveats' section at the bottom of the Map view/HTML and in the README file.
- Added: Tasker version 6.6.12-beta is supported.
- Changed: Embedded 'href=url...' videos are now referenced via '[▶️ VIDEO: url...]'
- Fixed: Slight spacing/newline problem with images in TaskerNet descriptions.
- Fixed: Not properly recognizing new paragraph in embedded html.
- Fixed: Under certain situations, TaskerNet description lines would be repeated.
- Fixed: The program is incorrectly reporting that no Gemini AI models are found if in debug mode.

## [9.0.4-9.0.5] 06-Nov-2025

- Added: Created an additional output trace log file if 'debug' is on for the Map view.
- Added: Tasker beta 6.6.11-beta is now supported.
- Added: Task action 'Assistant Volume' is now supported.
- Changed: Code optimized for improved Map view performance.
- Fixed: A program error occurs in 'guimap.py'.
- Fixed: Eliminate excessive blank lines in the Map view.
- Fixed: The Project's 'properties' inadvertently pick up the color for 'Luancher Task' if there is a launcher task.

## [9.0.3] 30-Oct-2025

- Fixed: Embedded HTML list items are not all being formatted correctly.
- Fixed: There are an excessive number of spaces in TaskerNet descriptions.
- Fixed: Properly handle ordered lists in embedded HTML.
- Fixed: Embedded HTML 'Title' tag is not displaying.

## [9.0.2] 20-Oct-2025

- Added: The 'strong', 'title', 'hr', 'figcaption' and 'legend' HTML tags are now supported.
- Added: Unrecognized HTML tags in labels and TaskerNet descriptions are now identified in the output as 'unmapped'
- Changed: No notable changes
- Fixed: List items in TaskerNet descriptions are not formatted properly.
- Fixed: Subtle errors in data mapping are going undetected.
- Fixed: Diagram view is using the wrong background color if the font is not 'Courier'

## [9.0.1] 15-Oct-2025

- Added: The 'Display Only' window now provides hotlinks to the associated line in the data for quick access.
- Added: Tasker version 6.6.6-beta is now supported.
- Added: The 'Extra Trigger' Profile event is now recognized.
- Added: Python 3.14 is now supported.
- Changed: The 'Google API Key' Tasker preference value is now hidden in the output for security purposes.
- Fixed: There are too many spaces between lines in labels and TaskerNet descriptions.
- Fixed: The Diagram view 'Top Task' and 'Bottom Task' buttons incorrectly overlay other buttons.
- Fixed: Incorrectly handling situation in which clicking on a hyperlink for an the object that no longer exists.

## [9.0.0] 12-Oct-2025

- Added: Support for Tasker version 6.6.4-beta.
- Added: 'Search Here' button has been added to the views, to begin the search at the current screen rather than at the top of the data.
- Added: 'Display Only' button has been added to the views, to display in a new miscellaneous window only those lines that match the search string.
- Fixed: 'print' statements are mistakenly displaying a list of directories at startup.
- Fixed: Gemini full model list is missing.
- Fixed: The text string '</div>' is found at the end of some Task actions in the Map view.
- Fixed: Program 'TclError' error on exit if all of the windows have been closed.

## [8.3.2] 05-Oct-2025

- Added: Embedded HTML now recognizes the 'big' tag.
- Fixed: Task 'TaskerNet descriptions' are not being displayed.
- FIxed: Program error when a hex color name is encountered.

## [8.3.1] 28-Sep-2025

- Added: Embedded HTML in labels and TaskerNet descriptions now support the 'pre', 'code' and table tags.
- Fixed: Extra blank lines are incorrectly added to TaskerNet descriptions.
- Fixed: "View Not Possible..." error message displays in GUI textbox incorrectly.
- Fixed: The space between lines of embedded HTML has been reduced so it better reflects TaskerNet descriptions and labels.
- Fixed: Underlined text is not displaying as such in embedded HTML tags.

## [8.3.0] 22-Sep-2025

- Added: Embedded HTML in labels and TaskerNet descriptions now support the 'pre', 'src' and 'style' tags. 'Style' tags and their contents are flagged.
- Changed: Support for the older configuration/setting JSON file format (12+ months old) has been dropped.
- Changed: The 'ReRun' and 'AI Analysis' buttons now exit and reload the program to eliminate Map view text size issues.
- Changed: Switched from Google's deprecated AI API to new generative API.
- Fixed: Incorrect spacing on list items in labels and TaskerNet descriptions with embedded HTML.
- Fixed: Embedded HTML 'href' reference in labels and TaskerNet descriptions are not properly recognized if it starts in column 1.
- Fixed: Labels and TaskerNet descriptions are displayed in the wrong font size. NOTE: It is still incorrect for Window.
- Fixed: Text in Map view is incorrect size after 'ReRun'.
- Fixed: GUI can sometimes close unexpectedly.
- FIxed: ChatGPT-5-mini model is misspelled.

## [8.2.1-8.2.2] 10-Sep-2025

- Added: TaskerNet descriptions with HTML are now handled like labels with HTML. The HTML is retained and the description is surrounded by a rectangle.
- Added: Labels and TaskerNet descriptions with html now recognize italicized/emphasized and bold text, as well as hotlinks.
- Changed: All Task labels are now outlined in a rectangle, rather than only those labels with HTML.
- Changed; Default font size for label and TaskerNet description text is set to that of the rest of the text in the Map view.
- Fixed: Various issues with embedded HTML in labels.
- Fixed: Formatting errors and missing commas in the 'To=' text if the Task action is a 'Variable Set'.
- Fixed: Not all embedded HTML in Task action titles is being properly displayed.

## [8.2.0] 29-Aug-2025

- Added: Task labels with embedded html are now displayed with that html (color, headings, lists) surrounded by a rectangle. This is a work in progress.
- Default AI model list has been updated.
- Changed: HTML in Task actions is now displayed as with HTML tags rather than having them removed.
- Changed: Lines that are very long are no longer identified with 'Continued >>>'.
- Fixed: Task actions with labels are not properly aligned if the 'pretty' option is selected.
- Fixed: Embedded HTML in task parameters are not appearing with their tags.
- Fixed: Diagram view shows 'Anchor {h3}{font color=...}' if there is a Task 'Anchor' in the configuration.

## [8.1.3-8.1.4] 31-July-2025

- Added: No new features have been added.
- Changed: Deprecated OpenAI default models have been removed.
- Changed: The color of the text in the Diagram 'Top Task' and 'Bottom Task' buttons has been changed to make these more visible when each button appears.
- Fixed: The GUI labels identifying the current single-named item are not being updated when going up one or more levels in the Map view.
- Fixed: 'Threading' error on exit after AI Analysis.
- Fixed: 'Invalid API Key' message appears for AI Analysis even though the API key is valid.
- Fixed: Unexpected program (normal) termination immediately after AI Analysis.
- Fixed: The 'Analysis is running in the background' message doesn't always appear.
- Fixed: Program error if running in non-GUI mode.

## [8.1.2] 29-July-2025

- Changed: 'What's New' now displays the new and previous 9 versions of the changelog rather than just the new version.
- Fixed: 'What's New' and 'Program Upgrade...' buttons always appear in the GUI even if no new version is available.

## [8.1.1] 27-July-2025

- Added: 'Extended' AI Model List is now available to include many more AI models in the GUI.
- Changed: Restructured the AI model handler to allow for the extended model list.
- Changed: 'Claude' AI models renamed to 'Anthropic'.
- Changed: Don't show the configuration in the web browser if doing an AI Analysis.
- Changed: Removed the 'please wait...' popup window for AI Analysis on Windows to eliminate a delay in the analysis.
- Fixed: Program error in the GUI if 'None' is selected as the AI model.
- Fixed: Entering an API key into the GUI does not update the 'Set' or 'Unset' message.
- Fixed: The error code message from Gemini has extraneous information.
- Fixed: AI Analysis is not working on Windows.
- Fixed: 'Upgrade to New Version' button is not automatically restarting MapTasker on Windows after the upgrade.
- Fixed: Saving the AI API key dialog can cause a program error when trying to save the window position.

## [8.1.0] 13-July-2025

- Added: Tasker version 6.6.3-beta is supported.
- Added: 'SecureTask Airplane Mode' plugin has been added.
- Added: Additional tooltips have been added to the GUI.
- Added: AI Llama model 'qwen3:1.7b' has been added.
- Changed: Tasks identified in Map view by hovering over a Project or Profile are listed as 'sorted'.
- Fixed: Initial GUI displays with a jitter effect due to resizing based on the saved settings.
- Fixed: Task action 'Call' is not appearing correctly.
- Fixed: Some Task action selected checkboxes are identified as '=1' rather than as '(selected)'.
- Fixed: The directory hotlink 'Up One Level' is not displaying in the Map View.
- Fixed: Incorrect output color in Map view if '\_color' is part of a variable name in a Task.
- Fixed: Caveat at the bottom referring to inactive and unreferenced global variables is not appearing if the display level is 5.

## [8.0.6]. 07-July-2025

- Changed: Code optimized to make it easier to pick up new changes in Tasker.
- Changed: The Diagram view jump-to-top-task and jump-to-bottom-task buttons are now dynamic, only displaying when appropriate.
- Changed: The AI Analysis output file is now saved with the date and time.
- Fixed: The GUI last-tab-used is not saved and restored if either 'Rerun' or 'Run and Exit' is selected.
- Fixed: Hover over directory name shows detail in the wrong background color in GUI on Windows.
- Fixed: The GUI default window size is not high enough to include the 'Reset' button.

## [8.0.5]

- Added: Tasker version 6.6.0-beta is supported.
- Fixed: 'Upgrade To Latest Version' GUI button is not working on Windows 11.
- Fixed: Program error in maputils is_color_dark when hovering over item in Map view and the background color is a hex value.
- Fixed: Task actions are double-spacing in the Map view on Windows.
- Fixed: AI Analysis window is missing the title.
- Fixed: Potential AI analysis loop if it this was left on in settings due to abnormal terminal.
- Fixed: Logging is not enabled if 'debug' is on in the saved settings at startup.
- Fixed: Program error if a new action argument is not yet supported.

## [8.0.4]

- Added: No additions.
- Changed: Gemini model 2.5 Pro has been upgraded from the preview model to 'gemini-2.5-pro'.
- Fixed: Ai-Analysis window is not getting the focus.
- Fixed: Numerous bugs when running on Windows 11.
- Fixed: Diagram and Map views are not being displayed in the defined background color.
- Fixed: The GUI 'hover tip' background and foreground colors are incorrect.

## [8.0.2]

- Added: The last 'tab' used in the GUI is now saved across sessions and restored on re-entry.
- Fixed: Closing the GUI window via the window icon is not saving the settings.
- Fixed: The diagram is not appearing in the default text editor if running with '-outline' option.
- Fixed: Changed error messages that referred to "Backup File" to read "XML File".
- Fixed: Debug option is not working.
- Fixed: Clicking on Map or Diagram view buttons in the GUI while either is already running causes an internal loop.

## [8.0.1]

- Added: Full support for Tasker version 6.5.8/9.
- Added: If selecting an unnamed Task to display from the single-name pulldown menu, display the owning Profile and Project names as well.
- Fixed: Clicking a directory hotlink can inadvertently go to a partial match of the Tasker object name.
- Fixed: Unable to change the color for unnamed Tasks.
- Fixed: Non-GUI mode abnormally terminates in diagram.py

## [8.0.0]

- Added: New 'List Unnamed Items' checkbox has been added to the GUI under the 'Specific Name' tab. Click on the text of the checkbox for details.
- Added: The Anthropic 'claude-opus-4-20250514' and 'claude-sonnet-4-20250514' AI models have been added.
- Changed: 'None or Unnamed!' in Profile names has been changed to 'Unnamed'.
- Changed: Gemini AI models 'gemini-2.5-flash-preview' and 'gemini-2.5-pro-preview' have been updated to the latest versions.
- Fixed: Too much javascript content is not appearing in the output.
- Fixed: Tasks with too many actions that have a '>' in the name are not hotlinks.
- Fixed: Program errors related to Tasks with no name.
- Fixed: Duplicate Tasks are displayed when hovering over Project or Profile name.
- Fixed: Selecting an unnamed Task in the GUI pulldown menu can not be found for display.

## [7.3.1]

- Added: Add unnamed Tasks (e.g. Scene related tasks) to the directory.
- Added: Hover over Profile now includes a list of Tasks in the Map view.
- Added: All unnamed Tasks now have a name consisting of the first action in the Task.
- Changed: 'Debug' mode no longer requires the XML file to be named 'backup'.
- Changed: Unnamed Tasks now have the name of the first action. Example: 'If %fast ~ no.475 (Unnamed)', where '475' is the Task id.
- Fixed: Hover over Task name in Map view gives program error if Task is not associated with a Profile.
- Fixed: 'Cancel Entry' button mistakenly leaves a '?' in the GUI.
- Fixed: Incorrectly including a '0' in the Profile name if it is anonymous.
- Fixed: Hover over a Project that has anonymous Profiles does display the Tasks under those Profiles.
- Fixed: Cleaned up unnamed Profile (conditional) names.
- Fixed: Task action output with 'continued >' lines are incorrectly being included in the action count.
- Fixed: Program error if searching for string in the Diagram view.

## [7.2.3]

- Added: Tasker version 6.5.6-rc is supported.
- Added: Two missing events and two missing plugins have been added.
- Added: Unnamed Profiles now have a name. See 'Changed', below.
- Changed: Unnamed Profiles are now listed as they are in Tasker, consisting of the conditions and are preceded by an asterisk and followed by a '(None or unnamed!).' plus unique ID number. Example: '\*Face Down (None or unnamed!).45'
- Changed: Unnamed Profiles now appear at the beginning of the Profile directory entries (all names start with '\*').
- Changed: Unnamed Tasks called by Scenes are now identified as 'Unnamed/Anonymous'.
- Changed: Extended Map view directory names from 40 characters long to 50 characters.
- Fixed: 'File Modified' event is not displaying 'File=' value.
- Fixed: Map view Scene elements are all misaligned.
- Fixed: The Map view is displaying duplicate Scene 'Properties --Task:...' details.
- Fixed: Program error if a 'Name' is associated with a Time or Day profile condition.
- Fixed: The Diagram view gets corrupted if the diagram is greater than 4500 characters in length (e.g. a massive diagram). The fix is to truncate those lines at 4500 characters.
- Fixed: Global variables are not appearing in the Map view.
- Fixed: Changed color settings are not being restored.
- Fixed: Hover over Task name in the Map view displays incorrect Profile and Project.
- Fixed: Hover over Scene name in Map view incorrectly displays HTML.
- Fixed: Owner display when hovering over search string in Map view is off the screen. Truncate the displayed results instead.
- Fixed: Program error if the progress bar window is closed during a loop condition.

## [7.2.2]

- Added: Gemini models "gemini-2.5-flash-preview-04-17" and "gemini-2.5-pro-preview-03-25" have been added.
- Changed: No changes.
- Fixed: Tasks with '<' or '>' in the name is not appearing correctly in the Map view.
- Fixed: Debug mode in GUI is not recognized.
- Fixed: Doing a Map or Diagram view can potentially invoke AI Analysis inadvertently.

## [7.2.0]

- Added: Hover over a matched search string in Map view displays all the matches from the 'Search'.
- Added: Ollama AI models 'exaone-deep', 'gemma3' and 'phi4-mini' have been added.
- Added: Deepseek AI 'deepseek-reaoner' model has been added.
- Added: Anthropic AI 'claude-3-7-sonnet' model has been added.
- Changed: Task 'Configuration parameter(s):' have been flattened (removed 'Continued >>>') if not doing 'Pretty' output.
- Fixed: If the 'Pretty' option is selected, properly align Profile condition arguments.
- Fixed: Task '[⛔DISABLED]' indicators are misaligned.
- Fixed: '<' and '>' are occasionally missing from IF conditions in the Map view.
- Fixed: Invalid progress bar window position hides the progress bar altogether.

## [7.1.2]

- Added: OpenAI's 'o1-pro' and 'gemini-2.5-pro-exp-03-25' AI models have been added (removed 'o1-preview').
- Added: Support for Tasker 6.5.3 Beta.
- Changed: Only display a 'Property' if it has a value or is checked.
- Fixed: Minor html formatting issues.
- Fixed: Events with multiple applications specified are not formatted properly.
- Fixed: Conditions associated with Profile States and Events are not displayed.
- Fixed: Profiles are being mis-identified as Launcher Tasks.
- Fixed: Program error if the XML file is not accessible during startup.
- Fixed: Program error on startup if the settings file is corrupt.

## [7.1.1]

- Added: Tasker version 6.5.1 Beta support (new 'Calendar' Task actions).
- Added: Closing the progress bar now also cancels the current view.
- Added: Scene Tasks have been added to the Diagram view.
- Added: Profile Events 'Network Changed', 'Pick Up Gesture', 'Fingerprint Gesture', 'Physical Activity', 'Clipboard Changed', 'Accessibility Services Changed', 'Device Unlock Failed' and 'Remote Action Token Changed' are now recognized.
- Added: Profile States 'Room', 'Reaching', 'Physical Activity', 'Matter Light', 'Data Usage', and 'Compass Orientation' are now recognized.
- Fixed: The current view continues to display as empty if closing the progress bar.
- Fixed: Screen WebElement 'Source=' HTML is missing and/or malformed.
- Fixed: States 'BT Status' and 'BT Near' not recognized.
- Fixed: Task action labels are not all displaying in the correct color.
- Fixed: Not correctly parsing action arguments that contain a '<'.
- Fixed: 'Run and Exit' after doing a 'Map' view from the GUI would display the wrong data in the browser.

## [7.1.0]

- Added: Task action 'Remote Action Execution' added.
- Added: Support for Tasker version 6.4.13
- Added: Event 'Intent Received' is missing the arguments.
- Added: Open AI 'gpt-4.5-preview' AI model.
- Added: Numerous Task action arguments have been added with the background synchronization with Tasker.
- Changed: Updated list of deprecated Task actions.
- Changed: Program data restructured to enable easier transition to future Tasker 'Task' action changes and improve accuracy.
- Changed: Removed no longer supported 'Gemini-1.0' and 'gemini-2.0-flash-exp' AI models.
- Fixed: 'UnboundLocalError' program error in scenes.py.ø
- Fixed: LLAMA AI Analysis fails due to improper API key when no API key is required.
- Fixed: Various Task action arguments were missing or incorrect.
- Fixed: Alignment of 'Configuration Parameter(s)' is not always correct if using 'pretty' option.
- Fixed: Program error if trying to close the progress bar window.
- Fixed: Removed redundant blank lines from the Map view.

## [7.0.2]

- Added: Task action 'Remote Action Execution' added.
- Changed: Updated list of deprecated Task actions.
- Fixed: 'UnboundLocalError' program error in scenes.py.
- Fixed: LLAMA AI Analysis fails due to improper API key when no API key is required.

## [7.0.1]

- Added: New Ai models added: gemini-2.0.flash, gemini-2.0-flash-lite-preview, gpt-4-turbo-preview
- Added: Task action "Get Pixel Colors' to map.
- Changed: Code optimizations.
- Fixed: Widget V2 missing the argument 'Ask To Add If Not Present'.
- Fixed: Program error when hovering over a Scene name in the Map view.
- Fixed: Program error in taskuniq.py.
- Fixed: MapTasker can not be installed with Python 3.13.2 or higher. Fixed so that it can run any 3.13.

## [7.0.0]

- Added: Hover tips for Scenes have been added to the Map view.
- Added: Claude AI (Anthropic), Gemini AI, and DeepSeek AI are now supported in the AI Analysis tab.
- Added: Support for multiple AI API keys.
- Added: Tasker Beta 6.4.12 supported.
- Added: Llama AI models 'deepseek-r1' and 'phi4' added.
- Changed: The GUI message box is now cleared before displaying an error during initialization.
- Changed: The AI API Key prompt has been modified for multiple keys, and for the identification of the current key to be used for the AI Analysis.
- Changed: The AI Model selection pulldown option list is now preceded by their owner: 'OpenAI', 'Claude', 'Gemini' and 'LLAMA'. Example: 'OpenAI: gpt-04', and each AI's list of models are now grouped together in the pulldown option list.
- Fixed: Program error if the AI model has not been set.
- Fixed: Ai Analysis of a single Task reports it as the Project owning the Task.
- Fixed: Keep the 'Analyze' tab active after an AI analysis.

## [6.1.1]

- Added: Added support for plugins: Muzei Wallpaper, Calendar Task, AutoTools OCR.
- Changed: Miscellaneous code optimized for performance.
- Fixed: Diagram connector alignment is somewhat corrected for Simplified Chinese, Korean and Japanese.
- Fixed: Removed extraneous blank line after Profile in the Map view.
- Fixed: Program error in Tkimage, when starting GUI if running via 'UV' Python package manager.
- Fixed: Program error in taskactn if debug is on.
- Fixed: Support Python 3.13.1

## [6.1.0]

- Added: Open AI new models 'o3' and '03-mini' have been added.
- Added: List Tasks with 'too many actions' warning at the bottom of the output with hotlinks to the Task.
- Added: The GUI has a slider to define the limit for 'too many Task actions' warning.
- Added: Additional tooltips have been added to the user interface.
- Changed: Updated the GUI help information.
- Fixed: Alignment of column heading in Project hover text is not correct.
- Fixed: Hover text for "Unnamed/Anonymous" Tasks is not correct.
- Fixed: Tooltips are too small to read.
- Fixed: Changing the Single Project, Profile or Task name uses the prior data in the Map view.
- Fixed: Task action arguments are not all aligned if 'Pretty' is selected.

## [6.0.6]

- Added: Scenes have been added to the directory in the Map view.
- Added: Open AI's 'chatgpt-4o-latest', and 'o1' models have been added.
- Added: Ollama 'llama3.3' model has been added.
- Changed: Hover text in the Map view for Projects and Tasks now display additional details.
- Changed: Unnamed/Anonymous Tasks are now displayed with an ID so that they can properly be parsed.
- Fixed: GUI Menu hover tooltips are displaying in a very small font.
- Fixed: Program error due to bad font name.
- Fixed: Projects with a trailing blank character are not properly recognized.
- Fixed: Numerous hover text issues.
- Fixed: Issue running AI Analysis with '01-preview' model.
- Fixed: When searching for the next or previous string in the Map or Diagram view, using the 'Top' button to navigate to the top does not restart the search from the beginning.

## [6.0.5]

- Added: Added a 'Buy Me A Coffee' button to the Debug tab in the GUI. :o)
- Added Tooltips to the GUI: hover over a button/checkbox/pulldown to get information about the command.
- Added: Hover over a Project/Profile/Task name in the Map view to get a description of the Project/Profile/Task. The information provided will be expanded over time.
- Added: New llama Ai models added: mistrel-nemo and tinyllama.
- Fixed: Highlighting (bold, underline, etc.) in the Map view is broken.
- Fixed: The program can get into a never-ending loop if the Ai analysis fails.

## [6.0.4]

- Added: Tasker 6.4.6 Beta is now fully supported (i.e. Widget V2 support).
- Added: Additional Profile Properties added to the output: Limit Repeats, Cooldown Time, Profile Variable Type.
- Added: Re-instituted the progress bar in the Map and Diagram views.
- Added: 'Profiles Per Line' option added to the Diagram view. Click on the '?' next to it for details.
- Added: Ollama models 'qwen2.5' and 'qwen2.5-coder' have been added.
- Changed: 'Go to top' and 'Go to bottom' hotlinks have been removed from the Map view in preference to the 'Top' and 'Bottom' buttons. 'Go to top' is still in the browser output.
- Changed: The popup window displaying 'The view is running in the background. Please stand by...' has been eliminated for improved performance.
- Fixed: Spacing for '[Continue Task After Error]' is incorrect in the Map view.
- Fixed: Diagram view is missing an occasional Task underneath it's Profile.
- Fixed: Eliminated potential 'Rutroh!...' output in the terminal.
- Fixed: The log file is not being generated if 'Debug' is turned on in the GUI.
- Fixed: Selecting a single named item in the GUI doesn't clear out the other single named items in the pulldown selection menus.
- Fixed: Program terminates abnormally if the Map or Diagram buttons are double-clicked.
- Fixed: 'Bottom Task' button points to the bottom Task's arrow rather than to the Task itself.

## [6.0.2/6.0.3]

- Added: 'Top Task' and 'Bottom Task' buttons added to the Diagram view when highlighting Task connectors, to jump to the top/bottom of the Task connector.
- Changed: The 'IA' Diagram view button has been removed since it is no longer needed.
- Changed: The progress bar in the Map and Diagram views has been removed temporarily due to a bug in some core python code.
- Changed: Python installations that use 'pyenv' version management, take note: tcl-tk has been upgraded to version 9 (brew install tcl-tk), which may cause an error when importing tkinter. If this error occurs:
  - if running python 3.11.10 or lower, then the new tcl-tk is not recognized and you will get an import error for 'tkinter'. Issue the commands (in the order specified):
    - 'brew uninstall tcl-tk',
    - 'pyenv uninstall 3.11.xx'
    - 'brew install tcl-tk8'
    - 'pyenv install 3.11:latest'
  - if running python 3.12.4, upgrade to 3.12.7 (the latest): 'pyenv install 3.12:latest'
  - Python version 3.13.0 works fine with the new tcl-tk.

- Fixed: Tasks identified as 'entry' or 'exit' in the Diagram view are not displaying any connectors.
- Fixed: Multiple Task6.0.2 on the same line in the Diagram view that are not found are not displaying '(not found)!' in the correct position.
- Fixed: Optimize the connector alignment in the Diagram view (performance enhancement).
- Fixed: The Diagram view has overlapping horizontal connectors in certain situations.
- Fixed: Diagram buttons disappear if the right side of window is shifted/resized to the left.
- Fixed: Clicking on 'Toggle Word Wrap' in the Ai Analysis results window causes a program error.

## [6.0.1]

- Added: Support for the latest 'Tasker 6.4.1 beta': new 'Widget V2' task action and other task action changes.
- Added: For task action elements that are either selected or not, display '(selected)' along with the element name (e.g. 'Continue Task Immediately (selected)').
- Changed: Improved the Diagram view performance.
- Fixed: Outer horizontal connectors in the Diagram view are too far to the right.
- Fixed: Program error during GUI initialization if previous run was for a single named item.
- Fixed: Output lines with 'Structure Output (JSON, etc)' are incorrectly displaying '&nbsp' string in front.

## [6.0]

- Added: The GUI 'views' now have a 'Top' and 'Bottom' button for quick navigation within the GUI views.
- Added: Allow the runtime option '-debug' to be carried into the GUI.
- Added: Ai analysis model 'llama3.2' has been added.
- Added: Python 3.13 fully supported.
- Changed: The Diagram view connectors have been shifted to the left as much as possible so that more can be seen within the view window.
- Fixed: The 'IA' Diagram button setting is being reversed (off rather than on, and vice versa) when restored during GUI initialization.

## [5.3.2]

- Added: Diagram view's Task connectors can now be clicked, with the mouse, to highlight the entire connection.
- Added: The "IA" button setting for the Diagram view is saved and restored between sessions.
- Changed: The Diagram view now includes all individual connectors to and from a Task, rather than a single connector for connections to/from the same Task.
- Fixed: Some connections in the Diagram view are not displaying correctly.
- Fixed: Hitting the 'Cancel' button on the file prompt is not clearing out the current file.
- Fixed: Settings are being displayed twice on initialization of the GUI.
- Fixed: Program errors on start up of GUI.

## [5.2.2]

- Added: Added the 'IA' (Icon Alignment) button next to the 'Diagram' view to enable/disable connector alignment if icons are in Task names for better performance with very complex diagrams. Refer to the view '?' (help) in the GUI for details.
- Added: Tasker object names are colored in the Diagram view.
- Fixed: Task with commas in their names do not display correctly in the Diagram view.
- Fixed: Task names with '[' embedded in can not be found when clicking on it's directory hotlink.
- Fixed: Diagram is missing bars (|) in some instances. Bars ares misaligned if the Task is not found.

## [5.2.0]

- Added: 'Up Two Levels' has been added to the Map view.
- Added: Ai analysis OpenAi models 'o1-preview' and 'o1-mini' have been added.
- Added: Ai analysis local models 'qwen2' and 'gemma2' have been added.
- Changed: Diagram rewrite to improve readability and performance.
- Fixed: Diagram displaying too much filler between tasks.
- Fixed: Tasks not found in the diagram are not all being identified.
- Fixed: Diagram is displaying duplicate tasks in the '[Calls -> list of tasks'.
- Fixed: Directory entries are incorrect if there is one or more ">" or "<" in the object name.
- Fixed: Ai-Analysis using a local model (e.g. llama3.1) is not working.
- Open Issue: The background color may not be correct if using the Firefox browser in light mode if the system default is dark mode.
- Open Issue: The Map view Project/Profile/Task/Scene names with icons are not displaying correctly if using highlighting (underline, etc.).
- Open Issue: Projects, Profiles and Tasks with a comma in the name may not display correctly.

## [5.1.2]

- Added: 'Up Two Levels' has been added to the Map view.
- Changed: Map view performance has been improved when using the directory hyperlinks for single names that are already in the view. It goes directly to the single named item in the current view rather than remapping the named item and redrawing the view.
- Changed: To remap a single named item in the Map view, the single named item must be selected from the GUI and the 'Map' view button must be reselected. Otherwise, it will simply display the single named item in the existing Map view.
- Fixed: Project/Profile/Task/Scene name highlighting is incomplete in the Map view.
- Fixed: Project/Profile/Task/Scene names with special characters in it are not displaying correctly.
- Fixed: 'Go to bottom' hotlink in Map view goes beyond the last entry in the list.
- Fixed: If no XML is loaded, the single name pulldown are still incorrectly loaded with the prior XML names.
- Fixed: No indication is given that the search string was not found in the Map and Diagram views.
- Fixed: Unnamed Profiles have a blank name rather than 'None or unnamed!' as the name in certain situations.

## [5.1.1]

- Added: "Go to bottom" has been added to the Map view to jump to the bottom of the view.
- Added: "Go to top" has been added to Profile, Task and Scene elements in the browser.
- Changed: Don't display the message, "You can find 'MapTasker.html' in the current folder." if displaying the Map or Diagram views from the GUI.
- Fixed: Ai Analysis response window size and location are not being restored on recursive calls.
- Fixed: Horizontal scroll-bars are not being shown in the GUI views.
- Fixed: Fetching xml from the Android device is not resetting the single Project/Profile/Task to none.
- Fixed: Program error if displaying the directory in the Map view.
- Fixed: Directory names in the Map view that exceeded 40 characters are not displaying correctly. Now they are truncated with "..." at end.
- Fixed: If working with a Scene-only XML file, specifying a single named item results in program exiting rather than issuing an error message.

## [5.1.0]

- Added: Search string support added to Map , Diagram and Ai Analysis views.
- Added: 'Toggle Word Wrap' added to Map, Diagram and Ai Analysis views.
- Added: Copy and paste support added to Map, Diagram and Ai Analysis views.
- Added: The Diagram view now respects the 'View Limit'
- Added: The 'View Limit' has additional increments of 15000 and 25000.
- Changed: The GUI 'Map Limit' has been renamed to 'View Limit'.
- Changed: The Ai Analysis default prompt has been changed from "how could this be improved:" to "suggest improvements for performance and readability:"
- Fixed: The Diagram view is printing '13' (old debug code).
- Fixed: Program error if a window is not defined.
- Fixed: view windows resizing are not being restored.
- Fixed: Hotlink colors are not correct in light mode.
- Fixed: Recursive Diagram views results in duplicated connections.
- Issue: A program error can occur in the external package 'Cria' when performing an Ai Analysis with a local (e.g. llama) model.

## [5.0.5]

- Added: "Go to top" hotlinks have been added to the 'Map' view to jump to the top of the map.
- Fixed: The 'Map' view directory entries have the wrong background color.
- Fixed: Project, Profile, Task and Scene name highlighting is not working in the 'Map' view.
- Fixed: Minor formatting changes in the 'Map' view.

## [5.0.3 and 5.0.4]

- Added: A message is printed indicating that the error "IMKClient Stall detected, _please Report_..." can be ignored on 'Map' and 'Diagram' views that take a long time to process.
- Changed: The background color for the directory has been darkened for dark mode and lightened in light mode to improve readability.
- Fixed: 'Diagram' view diagrams the entire project if a single Task is selected, rater than the Task's owning Profile.
- Fixed: 'Timeout=' Task action parameter is improperly formatted in the 'Map' view.
- Fixed: Notify Task action is incorrectly showing a zero value in the output.
- Fixed: 'Map' view gets a program error if a particular color is missing.
- Fixed: Saved color changes are being ignored if restoring the settings in the GUI.
- Fixed: The background color is not recognized in the 'Map' view.
- Fixed: 'Program error in 'Map' view.

## [5.0.2]

- Added: Display a message if 'Diagram' view is being processed in the background.
- Added: 'Map' view now has a "Up One Level" directory hotlink if a single Profile or Task is being mapped.
- Added: A progress bar has been added to the GUI to show the progress of the 'Diagram' view.
- Added: Tasker beta 6.14 'Remote Execution' Task action and associated preferences are now recognized.
- Changed: The 'Map' view directory hotlink for a Task unassociated with a Profile will now point up to the owning Project rather than the entire configuration.
- Changed: The GUI progress bar now shows a smoother color scheme transition (red through to green).
- Fixed: If Profile has no name, say so in the 'Map' view output.
- Fixed: The GUI list of Tasks incorrectly showed some Tasks names that were not proceeded by "Task:".
- Fixed: Program error if changing the indentation amount and then display the 'Map' or 'Diagram' view.
- Fixed: Moving a 'Map', 'Diagram' or 'Tree' view window will not change the window position on consultive displays of the same view.
- Fixed: 'Map' view does not work if colors have not yet been defined.
- Fixed: Task action 'Browse URL' is missing the detailed parameters.
- Fixed: Performing a 'ReRun' proceeded by a 'Map' view with a single Task selected results in output not related to the single Task.
- Fixed: 'Map' view output spacing for Projects and Scenes is incorrect.

## [5.0.1]

- Added: 'Map' view 'Map Limit' pull-down added to the GUI to control the processing time when generating the map.
- Added: The new 'llama3.1' Ai model added to the 'Analysis' tab.
- Added: A progress bar has been added to show the progress of the 'Map' view.
- Fixed: Invalid spacing appears in the Map view directory list.
- Fixed: Spacing for parameters with "Pretty" enabled is slightly off in the Map view.

## [5.0.0]

- Added: Support for Tasker Release 6.3.12.
- Added: 'Intensity Pattern' is now included with the "Notify" Task action.
- Added: Open Ai model 'cpt-40-mini' added to the 'Analysis' tab.
- Added: Directory (hotlinks) are now supported in the 'Map' view within the GUI.
- Changed: Nothing has changed.
- Fixed: The 'Map' and 'Tree' views are not including Tasks that are not part of a Profile.
- Fixed: 'Map' view global variables are not displaying properly.
- Fixed: A caveat is not displaying properly.

## [4.2.2]

- Added: Display a "Please stand by" message while building the 'Map' view from the GUI.
- Added: Name highlighting (bold, underline, italicize and highlight) are now supported in the 'Map' view.
- Changed: Removed non-user modifiable arguments from the user settings file, 'MapTasker_Settings.toml'.
- Fixed: 'Update to Latest Version' gives a program error even though it still works.
- Fixed: Formatting for 'Configutration Parameter(s):' in the 'Map' view is incorrect.
- Fixed: If 'Get Local XML' is selected in the GUI and returns bad XML, the 'Current File' is not updated to 'None'.
- Fixed: If 'Tree' view is selected and there is no XML loaded, the error message says the 'Map is not possible rather than the 'View is not possible'.

## [4.2.1]

- Added: Color added to the Map View in the GUI.
- Fixed: The Map View formatting has been corrected.
- Fixed: Program terminates if doing a second "Map" view request with a single name selected.
- Fixed: Program abend if no XML file loaded when trying to get display a Map/Diagram/Tree view after having selected a single name.
- Fixed: The GUI 'Views' are incorrect if switching from one single name to another.
- Fixed: Parameters and arguments with embedded '<' and '>' characters were not appearing in the output.

## [4.1.1]

- Added: 'Cancel Entry' button added to 'Select XML From Android Device' prompt in GUI.
- Added: 'View' buttons now display the configuration 'Map', 'Diagram' or 'Tree' right within the GUI.
- Added: Hyperlinks have been added to the help text in the GUI.
- Changed: Added verticle scrollbars to the Analysis and Diagram Views output windows.
- Fixed: Help information in text box dopes not get removed once displayed.
- Fixed: Some window positions not saved under certain situations.
- Fixed: Unreference global variable values are not displaying properly.
- Fixed: Project global variables are not displaying if the display level is 5.
- Fixed: Program errors if doing a "Rerun" with "Debug" on.

## [4.1.0]

- Added: If 'Debug' is on and trying to get new XML data, then display the message that 'backup.xml' is being used.
- Added: Three new analysis models have been added: "qwen", "codellama" and "aya".
- Changed: Reemoved the requirement to manually install Ollama since it is now included.
- Changed: Simplified the ReRun option for Windows users.
- Fixed: GUI labels are difficult to see if in "light" appearance mode.
- Fixed: The saved GUI 'appearance' mode is not being restored on reentry to the GUI.
- Fixed: If no Project in XML, then the outline is blank.
- Fixed: A bad XML file was not properly being reported in the GUI.
- Fixed: Program error when getting XML from Android device.
- Fixed: GUI program error if no file has yet to be selected.

## [4.0.12] 18-June-2024

- Changed: Moved the 'Get XML from Android Device' button to avoid overlap with font selection button.
- Fixed: Restored font is not showing as the default font in the GUI.
- Fixed: The Ai Analysis window incorrectly hangs around from the previous analysis while doing a new analysis.
- Fixed: If displaying a single task only, the total number of Profiles displayed included the total for all Profiles under the Project in which the Task is contained, rather than just 1.
- Fixed: The 'Set Prompt' Ai Analysis dialog window is not always selectable.
- Fixed: "Reset Settings' does not reset the font to the default monospace Courier font.
- Fixed: Program error if trying to run analysis with no XML data loaded.
- Fixed: 'Run Analysis' button turns pink even if there is no model selected.
- Fixed: Select Project/Profile/Task names not working properly if there are none to select.

## [4.0.10/4.0.11]

- Fixed: Updating the program from the GUI doesn't reload the program with the new version just updated.
- Fixed: Color picker causes a program error.

## [4.0.9] 11-June-2024

- Added: Save the Treeview and Color Picker window positions and sizes, and restore the last-used position and size for each.
- Added: Support for Tasker version 6.3.10-rc.
- Added: Missing 'Device Admin/Owner' actions: Uninstall App, Perrmission, Clear Device Owner.
- Changed: Major overhaul of the README file.
- Fixed: Program error if Task action parameter is out of range (e.g. not yet defined).
- Fixed: Color picker does not show up after having done a 'ReRun'.
- Fixed: Tree view under Windows is not getting the proper arrow icons.

## [4.0.8]

- Added: The Ai Analysis models 'mistrel', 'codegemma', 'gemma', 'deepseek-coder' and 'phi3' have been added.
- Added: The model name and object name are now displayed with the Ai analysis response.
- Added: The message that the analysis is running in the background has been animated for awareness.
- Added: The pulldown menus for selecting a single object now includes "None" so that it can be used to clear the selection without having to resort to a 'Reset Settings' in the GUI.
- Added: Three additional Tasker preferences have been mapped and one has been corrected.
- Changed: Ai models are now listed alphabetically, with the last-used model listed first. The default of 'None (llama)' has been removed.
- Fixed: The 'ReRun' command caused the error message: 'Task policy set failed...'.
- Fixed: If doing a single object (Project/Profile/Task)and doing Tasker Preferences, Preferences were empty. Display appropriate message in output.
- Fixed: Getting XML file from Android device did not reset the local file pointer, causing a conflict between the two.

## [4.0.7]

- Added: An entire project can now be analyzed via the 'Analyze' tab.
- Changed: Redefined the default window size for the GUI so that it is large enough for asll of the fields to show appropriately.
- Fixed: Analysis API key is showing 'Set' when, in fact, it is unset.
- Fixed: Realigned the GUI fields for getting the file from the Android device.
- Fixed: Incorrectly defining Android device attributes when selecting "Get XML from Android Device" and then cancelling this option in the GUI.
- Fixed: If displaying the outline and processing only a single Profile, then the outline is showing all Projects rather than just the Project this Profile is a part of.
- Fixed: In certain circumstances, if doing a single Profile or Task, the containing Project/Profile would also be saved in the settings.

## [4.0.6]

- Added: Save and restore the Analysis Response window.
- Added: GUI messages with "True/False/On/Off" settings now display in appropriate colors.
- Changed: The 'List XML Files' button color is now the same as the 'Click Here to Set XML Details' button.
- Changed: Position the 'Analysis is running...' message over the GUI window.
- Fixed: Corrected the alignment of the GUI buttons for getting the XML from the Android device.
- Fixed: The GUI startup time is improved slightly.
- Fixed: The 'Report Issue' button is missing.
- Fixed: Text message window is not using the current font.

## [4.0.3/4.0.4/4.0.5]

- Added: Restore the GUI window to the last-used position and size.
- Added: The ability to change the prompt used for the Profile/Task analysis has been added.
- Added: Going forward, if a new release is available, the GUI will provide a "What's New" button. You will be able to see what is changing before applying the changes.
- Added: Ai Analysis now supports the new OpenAI "gpt-4o" model.
- Added: Support for Tasker 6.3.8 Beta code.
- Changed: Widened the GUI window slightly for better readability.
- Changed: 'Specific Name' items are now available via a pulldown menu. It is no longer necessary to enter the names through a text input box.
- Changed: The settings file now sorts the colors to use by name.
- Fixed: The 'Reset' button in the GUI is not resetting the analysis model.
- Fixed: If 'Get Local XML' is selected in the GUI, the analyze Profile and Task list is not updated.
- Fixed: The 'Specific Name' tab has the label for the 'Colors' tab in the GUI.
- Fixed: Under certain situations, the GUI will use the old data even after getting a new XML file.
- Fixed: Occasion program abnormal termination when selecting a specific Project or Profile that has a Scene.
- Fixed: The program occasionally terminates abnormally when trying to save the settings file.

## [4.0.2]

- Added: Center the GUI window on the screen.
- Added: A popup window will display when analysis is running in the background.
- Fixed: The XML obtained via the 'Get Local XML' button is not saved in the settings.
- Fixed: A restored XML file name based on saved settings is not being displayed in the GUI.
- Fixed: Properly terminate the program if the GUI window is closed.
- Fixed: The GUI's 'Appearance Mode', 'Tree View' and 'Reset' buttons disappeared.

## [4.0/4.0.1]

- Added: Ai analysis support for Profiles and Tasks: both ChatGPT (server-based) and (O)llama (local-based).
- Added: Display the current file in GUI.
- Added: A new 'Get Local XML' button has been added to enable the GUI to get the local XML file and validate it for analysis.
- Changed: GUI color settings are now displayed in their colors on the startup of the GUI.
- Changed: GUI warning messages are now displayed in orange rather than red.
- Fixed: The program gets runtime errors if the settings saved file is corrupted.
- Fixed: The settings are not properly saved upon exit from the GUI.
- Fixed: Removed error message 'Program canceled by the user (killed GUI)' if the 'Exit' button is selected.
- Fixed: If the Android file location is specified on startup and the file is found on the local drive from the previous run, then use it and don't prompt again for it.
- Fixed: The GUI message window was not fully expanded.

## [3.2.2]

- Added: Add date and time to the output heading.
- Added: Add 'Display Prettier Output' to the GUI Help text.
- Changed: Scene elements with no geometry will no longer display 'n/a' for geometry values.
- Changed: If using the '-pretty' runtime option, trailing commas are removed since the arguments are already separated.
- Changed: Scene element names placed before element type for clarity.
- Changed: Moved the location of the 'Upgrade To Next Version' button in the GUI so that it doesn't overlap with another button.
- Fixed: Using the '-pretty' runtime option causes the string "Structure Output (JSON, etc)" to be incorrectly broken at the comma.
- Fixed: The '-pretty' option is not properly formatting Task action values or Profile conditions in the output.
- Fixed: Scene 'Properties" elements are being displayed with an invalid name.

## [3.2.1]

- Added: A new 'display detail level' of 5 (the new default) has been added to include Scene element UI and properties details.
- Added: Display the change log for the current release at the end of the Help information in the GUI.
- Added: A new runtime option '-pretty' will format the output such that each Project/Profile details, Task action's parameters, Scene element details, etc. are aligned on a separate line.
- Fixed: If a Scene has a sub-scene layout, output the details of the sub-scene.
- Fixed: Task action 'Stop' with Task name has an extra comma in the output.
- Fixed: When displaying a single Project, the Project line details are not displayed (e.g. Launcher Task).
- Fixed: If the XML file has been obtained from the Android device, don't prompt for the file again if doing a specific Project/Profile/Task.
- Fixed: On startup of the GUI, the information about the Android device and single Project/Profile/Task name are not displayed if restored from backup settings.
- Fixed: Scene sub-elements (e.g. Layout)are missing from the output.
- Fixed: If only doing a single Project with the '-directory' runtime option, some scene hotlinks in the directory do not work.
- Fixed: Twisty setting is not being restored on a rerun.
- Changed: Scene elements are now displayed as 'Element of type xxxx' to more clearly identify the element type (e.g. type: Text, Rect, Button, Image, etc.).
- Changed: Output Task action fields and values changed from "field:value" to "field=value" fo

## [3.1.8] 08-April-2024

- Added: A ruler line has been added to the output as a break to indicate the end of a Project.
- Added: A new button, 'Clear Messages', has been added to the GUI to empty the text message box.
- Added: Display all of the settings that are initially restored with the start of the GUI.
- Added: If the GUI is started along with the '-reset' option then display this in the message box.
- Fixed: The GUI is displaying 'Settings Restored' twice upon entry.
- Fixed: 'SyntaxWarning: invalid escape sequence' error messages if running with Python 3.12 or greater.
- Fixed: The GUI 'Restore Settings' now also includes the display of the colors restored.
- Changed: GUI messages were revamped to provide better details.
- Changed: Keep message history in GUI and retain each message's color.

## [3.1.7] 28-March-2024

- Fixed: Eliminate reading the XML file twice when running from the GUI.
- Fixed: The GUI gets a 'Backup File not found' error message if displaying the treeview after having restored the settings.

## [3.1.6] 25-March-2024

- Fixed: When selecting a single item to display in the GUI, the display of that name has additional invalid information.
- Fixed: Selecting bad XML from the GUI causes immediate exit instead of returning to the GUI.
- Added: Display a Tree View of the XML from within the GUI, via the new 'Tree View' button.
- Changed: Gui 'Run' command has been renamed 'Run and Exit'.
- Changed: Clear message history in GUI when an error occurs.

## [3.1.5] 17-March-2024

- Fixed: The wrong changelog information is being displayed with a new version update in the GUI.
- Fixed: The GUI 'Upgrade to Latest Version' button is sitting on top of the 'Report Issue' button.
- Fixed: The GUI 'Just Display Everything' button is missing.
- Fixed: The alignment of the Android XML fields in the GUI is off.
- Changed: The 'Get XML Help' button in the GUI is now called 'Get Android Help' for clarity.
- Added: The GUI message window now displays the message history.

## [3.1.4] 08-March-2024 (includes 3.1.3 changes)

- Fixed: File error displayed after getting the list of Android files in the GUI.
- Fixed: The Task name does not appear if the XML consists solely of a single Task.
- Fixed: If the 'Get XML File' IP address is a valid address on the local network but not accepting access via the port given, specify this in the error message.
- Changed: Don't reread the Android XML file if "Run" has been selected since we've already read the file to validate the XML.
- Changed: Improved the GUI help information for using the 'List XML File' button/feature.
- Added: The GUI has a new button to 'Report Issue', which can be used for issues and new feature requests.
- Added: The GUI 'Color" tab now has a button to reset all Tasker objects to their default colors.

## [3.1.2] 04-March-2024

- Fixed: Icons in Profile and Task names are invalid due to bad encoding.
- Fixed: GUI "?" left in the window after "Get Backup from Android Device" completed.
- Fixed: The automatic check for updates was not working due to a problem with the 24-hour check.
- Changed: All references to "Backup" in the GUI have been changed to "XML".

## [3.1.1] 01-March-2024

- Fixed: The GUI "Cancel" backup button overlaps the input field for the Android file location.
- Fixed: In the GUI, the display of the Android file location is sitting on top of the "Restore" button if the file location is long.
- Fixed: Removed a leftover debug print statement in the diagram code.
- Fixed: If the XML contains only a single Task, Profile or Scene and no Project, then nothing would be output.
- Fixed: Properly handle invalid XML files that don't parse.
- Fixed: Possible loop processing XML code with bad encoding.
- Added: New runtime argument "-file" is used to point to a specific XML file to use (e.g. -file ~/Downloads/backup.xml) instead of being prompted to select the file.
- Added: New ability in GUI to list the Android XML files for selection and select the XML file from the list, rather than manually enter the file location. See README for details.
- Added: The XML file is validated in the GUI before the 'Run' button is selected.

## [3.1.0] 22-February-2024

- Fixed: Program error in runcli.py
- Fixed: The GUI was not displaying the fact that a single object (Project/Profile/Task) is being displayed on entry based on the settings restored.
- Fixed: Missing comma in the last argument of the Task action details.
- Fixed: Various changes in support of MS Windows.
- Fixed: GUI displayed "None" for the "Display Detail Level" setting when selecting "Just Display Everything!" rather than the actual set level.
- Fixed: Removed a duplicate Task action code.
- Fixed: Unreferenced global variables were not being displayed.
- Fixed: Cancel the "Get backup from Android device" didn't cancel the process.
- Added: MapTasker has now been tested and verified to run on Microsoft Windows 11.
- Added: Support for Tasker 6.3.3-beta's "Get Network Data Usage" and the rename of "List File/Folder Properties" to "Get File/Folder Properties".

## [3.0.5]

- Fixed: The table colors for Global Variables are wrong if not also displaying the Directory.
- Fixed: The absence of the runtime option "-GUI" was overridden by the restored savings and required the "-reset" option to stop the GUI from starting. Now, the presence or absence of this "GUI" setting in the runtime options overrides the saved settings.
- Fixed: Tasker grand totals at the end now reflect the number of Projects/Profiles/Tasks/Scenes displayed and not the total in the Tasker configuration.
- Fixed: Corrected README file to reference the older MapTasker as version 2.6.3 rather than 3.6.3.
- Changed: Eliminated list style in output to ensure proper alignment of Projects/Profiles/Tasks/Scenes.
- Changed: Eliminated bullet color runtime option (-cBullet color_name) since there are no longer any bullets.
- Changed: Task entry and exit indicator from "<<<" to "⬅".
- Changed: When identifying a Project in the output, such as "Project project_name, put a single quote around the name (e.g. Project 'project_name') for clarity.
- Added: Disabled Profiles and Tasks now display as [⛔ DISABLED

## [3.0.3]

- Fixed: Eliminated redundant and unused code.
- Fixed: A program error occurs with the use of a unique runtime combination of options.
- Fixed: The program gets an error if debug is on and the file "backup.xml" is not found.
- Fixed: Setting the runtime option of "-detail 0" via the command line is ignored.
- Added: Support for Tasker 3.6.1 with the following new Task actions: Device Admin, Array Compare, List File/Folder Properties.
- Added: Support for Tasker 3.6.1 with "Used Memory" as a Test Tasker task action option.
- Added: Recognize a few additional Tasker preferences.
- Added: The runtime argument "-font help" will print the list of valid monospace fonts on your system.

## [3.0.2]

- Fixed: Program error if the settings file is not found.

## [3.0.1]

- Changed: The minimum version of Python is now 3.11.7 for TOML file settings support.
- Changed: README updated to reflect the new minimum version of Python and newer sample screenshots.
- Changed: Updated prerequisite versions for "customtkinter", "ctkcolorpicker" and "pillow". Eliminated "packaging" prerequisite.
- Changed: The default dark background color has been changed to a dark gray/brown color.
- Changed: Eliminated the "-save" and "-restore" runtime options. These are replaced by the "-reset" runtime option.
- Changed: Force plug-in configuration parameters to appear on separate output lines.
- Fixed: Unable to get the program version ('-version') if the last run was with the GUI.
- Fixed: The Task action arguments were being displayed out of order.
- Fixed: Not handling Task anchors properly.
- Fixed: Removed "save" and "restore" from the display of runtime options, which caused error messages to appear in the output.
- Added: The settings are now saved in the TOML format and can be user-viewed and/or edited. If a saved file is still in the old format, it will automatically be converted.
- Added: new "tomli_w" prerequisite for TOML file settings support.
- Added: "Time Zone" to the Task action "Parse/Format DateTime".
- Added: "Configuration Parameters" for Plugin actions.
- Added: "AutoCast" plug-in recognition.
- Added: If fetching the backup XML file from the Android device, display the 'android\_...' settings in the GUI.

## [2.6.3]

- Changed: The runtime options to fetch the backup file from the Android device have changed.
  See the 'Added" section. '-backup' is no longer supported.
  If the old options exist in the saved runtime file, they will automatically be converted to the new runtime option format.
- Changed: The runtime option '-appearance' can no longer be abbreviated as '-a'.
- Changed: The old format for the saved settings that date back to the year 2022 is no longer supported.
- Changed: Updated README to reflect new '-android\_...' runtime options.
- Changed: The GUI message box now only displays the current message and not any previous messages.
- Fixed: README had a bad reference to the supplemental information regarding Tkinter.
- Fixed: If the backup file is not found on the Android device via the GUI, the program ends rather than catching the error in the GUI.
- Fixed: Gracefully handle invalid command line options.
- Added: The runtime options for fetching the backup file directly from the Android device are 'android_ipaddr', 'android_port', and 'android_file'.
- Added: Added additional Task properties.

## [2.6.2]

- Changed: Eliminated PSUTIL dependency.
- Changed: On entry to the GUI, the individual items that have been automatically restored are no longer displayed in the text message window.
- Fixed: The "Rerun" command under certain conditions would never end.
- Fixed: Normal exits were not displaying the message that all had ended normally.
- Fixed: The saved runtime arguments were restored twice if using the GUI.
- Added: Recognize AutoLocation plugin (Geofences) for Task actions and Profile Events.

## [2.6.1]

- Changed: The runtime options are now automatically saved on exit and restored on entry. The runtime options '-save' and '-restore' have been removed.
- Changed: The "Rerun" GUI option has been modified to use PSUTIL to avoid a program error.
- Changed: The migration functionality to support the older internal backup file format has been removed.
- Fixed: "Rerun" causes program error.
- Fixed: Program error writing diagram file (MapTasker_Map.txt) if on Python version 3.10.
- Fixed: Fixed bug in the program when opening output file if on Python version 3.10.
- Fixed: Program error if the window is closed before entering any input into the GUI.
- Added: New "-reset" runtime option to reset the program to the default settings rather than restore and use saved settings.
- Added: Added: Performance enhanced for outline/diagram

## [2.5.4]

- Changed: Anonymous Profiles and Tasks in the outline now have a unique number associated with each.
- Changed: Better arrow spacing in the outline diagram map.
- Changed: Moved the position of the down arrows in the diagram closer to the beginning for legibility.
- Fixed: The GUI allows invalid port and file location input on the "Get Backup from Android Device" input field.
- Fixed: The outline diagram is missing some links between called and caller Tasks.
- Added: Added: The GUI messages for getting the backup file from the Android device are clearer.
- Added: Add a header under grand totals at the end of the output.

## [2.5.3] 2023-Dec-08

- Changed: Anonymous Profiles in the outline now have a unique number associated with each.
- Fixed: The total counts and end of the output are wrong if doing a single Profile or Task.
- Fixed: The outline displayed Tasks under "No Profile" which were, in fact, under a profile.
- Fixed: In the GUI, selecting everything did not set the detail display level to 4.
- Fixed: The GUI did not properly position the "Fetch Backup from Android Device" input field.
- Fixed: The GUI was not picking up the correct default font in the font option pulldown.
- Added: The GUI messages for getting the backup file from the Android device are clearer.
- Added: Add a header under grand totals at the end of the output.

## [2.5.2] 2023-Dec-04

- Changed: Task action "continue limit" increased from 50 to 75 lines before it is cut off.
- Changed: Slight performance optimizations.
- Changed: Renamed depricate.py to deprecate.py
- Fix: Cleaned up this file for legibility.
- Fix: The program abends if the GUI window is closed.
- Added: The task action code was added to recognize the Termux plugin.

## [2.5.1] 2023-Nov-21

- Added: GUI 'Fetch Backup from Android Device' Help button and information added.
- Added: GUI improved color settings display of changes.
- Added: GUI single item (Project/Profile/Task) selection status is displayed.
- Changed: Default display detail level (runtime option 'detail) is now 4. I was 3.
- Fixed: Stay in GUI if the cancel button is selected when prompted for the backup file.
- Fixed: GUI messages are not being cleared before displaying new error messages.
- Fixed: GUI labels that are reused were displaying previous text in the background.
- Fixed: Cleaned up the spelling of this file.

## [2.5.0] 2023-Nov-15

- Changed: Rewrite code to improve performance and maintainability.
- Changed: Renamed the files: "deprecated" > "depricate", "getputarg" > "getputer", "variables" > "globalvr", "shellsort" > "shelsort" for OS compatibility.
- Changed: A "rerun" now clears all settings after the run to avoid ever-growing memory demand.
- Fixed: The GUI now pings the IP address of the Android device to make sure it is reachable before fetching the backup from it.
- Fixed; The GUI "Get Backup FFrom Android Device" button is now properly formatted after usage.
- Fixed: Task action "Stream" missing the colon to offset the name from its setting/value.
- Fixed: Configuration diagram not accounting for icons in names, causing miss-alignment.
- Fixed: Program error if displaying a single Project/Profile/Task.
- Fixed: Outline displays everything when doing only a single Project/Profile/Task.
- Fixed: GUI Appearance Mode not being applied to the output.
- Fixed: Inadvertently displaying "Project:" twice when displaying a single Project only.
- Fixed: Clean up memory if doing a rerun.
- Fixed: Rerun not working properly if displaying only a single Project/Profile/Task.
- Fixed: "everything" runtime option not setting the display detail level to 4.

## [2.4.6] 2023-11-02

- Changed: GUI prompt to fetch backup from Android device now prompts with the default value for easy entry/modification.
- Added: Caller-to-Called Tasks are now individually identified in the Configuration diagram/map.
- Fixed: Configuration diagram/map "No Profiles" box includes Tasks that do have Profiles.

## [2.4.5] 2023-10-29

- Added: Code optimizations.
- Added: Missing Task plugin action AutoWear Dialog.
- Added: "Called Tasks" and "Called By Tasks" added to the configuration map (file MapTasker_Map.txt).
- Fixed: For Kid apps, remove the colon from "Kid app:" since it makes it look like the app is missing.
- Fixed: Set a timeout of 10 seconds for obtaining backup from the Android device.
- Fixed: Various plugin Task actions were not getting the correct plugin name although values were correct.
- Fixed: Added missing dependency on packaging by 'Customtkinter'.

## [2.4.3] 2023-10-13

- Added: When changing a specific color in the GUI, a sample of the new color will be displayed.
- Added: Configuration "map" now includes Tasks not associated with any Profile, entry/exit Task flags.
- Added: New display level of "4" to include the display of a Project's and all unreferenced global variables.
- Changed: Restructured code for performance.
- Changed: Displaying a single Task no longer forces display detail of 3.
- Fixed: GUI option "Just display everything" was not properly setting the Display Detail Level.##‘.
- Fixed: Program error if displaying a single Task.

## [2.4.1] 2023-09-30

      -  Added: Configuration Map, saved as "MapTasker_map.txt", added to Configuration Outline
      -  Added: Further code optimizations.
      -  Added: Outline now includes Task pointers to other Tasks (via Perform Task action).
      -  Added: Outline now includes Tasks in Project not associated with any Profile.
      -  Added: Task icon information is now included in the output.
      -  Changed: Profile/Task "Properties" added "...." for better visibility.
      -  Changed: Updated text in README and help for the "-outline" runtime option.
      -  Changed: Runtime option "twisty" is only allowed if "detail=3" (full detail).
      -  Fixed: Tasks with "No Profile", at the end of the output, are now properly formatted.
      -  Fixed: Properly remove trailing commas from Task actions.
      -  Fixed: Profile and Project properties are displaying in the wrong color.
      -  Fixed: Display detail level of 0 (zero) not showing properly or with enough detail.
      -  Fixed: GUI Restore not displaying the correct message for "Display Detail Level".
      -  Fixed: When displaying a single Project/Profile/Task, the grand-total counts did not reflect the single item.

## [2.3.6] 2023-09-18

      - Added: program optimizations for performance and memory usage.
      - Added: Further code and html optimizations.
      - Changed: Switch to inline CSS for colors and font, saving on output HTML size and better formatting.
      - Changed: changed the color of negative (False, None) values for runtime settings to make it easier to identify.
      - Changed: If only displaying a single Task, display the Profile's Scenes as well.
      - Changed: Bullets changed to diamonds.
      - Fixed: Selecting a single Project/Profile/Task name in GUI doesn't display the selection in the message box.
      - Fixed: Displaying any text in the GUI textbox after restoring settings does not get displayed.
      - Fixed: Incorrectly displaying directory for items not in the output.
      - Fixed: The color for labels was not correctly set.
      - Fixed: GUI single name error message displaying in green rather than red.
      - Fixed: Task's extra properties (priority, collision, etc.) not displaying correctly.

## [2.3.0 -2.3.5] 2023-09-06

      - Added: Some pazazz for user experience to the '-version' runtime option.
      - Added: New runtime option '-outline' to display Configuration Outline at the end of the output.
      - Added: New GUI Option: Just Display Everything- no need to click each display option checkbox.
      - Added: GUI text/info box font now reflects the font selected in the GUI.
      - Added: Added 'Display Help' button to GUI. Clicking displays help text.
      - Changed: Output error messages in red.
      - Changed: Rearrange GUI buttons to keep all display options in column 1.
      - Changed: Runtime options in output are now aligned for improved readability.
      - Fixed: Runtime arguments of a single letter (e.g. '-e' instead of '-everything') not being recognized.
      - Fixed: Outputing "MapTasker Version" twice in the heading.
      - Fixed: Specifying a specific Project/Profile/Task in GUI causes an error in the saved settings file.
      - Fixed: Program error when selecting color within GUI.
      - Fixed: Fetching backup.xml from the Android device could incorrectly fail with the 'Invalid URL!' error message.
      - Fixed: Runtime option '-everything' was not including Tasker's preferences

## [2.2.1] 2023-08-30

      - Fixed: The condition "matches regex" and "doesn't match regex" are incorrectly reversed.
      - Fixed: If conditions missing compound conditions like AND and OR.
      - Fixed: Profile compound condition format with "and" not consistent with If component "and" statements.
      - Fixed: Enlarged the images in the README file.
      - Changed: Further optimized the code

## [2.2.0] 2023-07-27

      - Added: New '-font' runtime argument to specify a specific (monospace) font to use for the map display. The default is 'Courier'.
      - Added: New '-runtime' runtime argument to display all of the runtime arguments and their settings at the beginning of the output.
      - Added: GUI updated to include help information about the Debug tab.
      - Changed: Updated GUI for the 'Font To Use' selection option and 'Display Runtime Settings' checkbox (under the 'Debug' tab).
      - Changed: Optimized code.
      - Changed: Updated README file with new runtime options.
      - Changed: Runtime argument to display Tasker Preferences option -p remove.  Now only -preferences
      - Fixed: Fixed missing 'restore' runtime option.
      - Fixed: Program error if restoring runtime settings and no indentation is specified.
      - Fixed: Program error when the runtime argument does not exist in the saved settings file.
      - Fixed: GUI 'Cancel' button now works.  Remove the message saying that it doesn't work.
      - Fixed: Output contains the unneeded extra commas.
      - Fixed: Runtime option -e (everything) not including Tasker Preferences.

## [2.1.2] 2023-07-18

      - Added: New '-indent' runtime argument to control the amount of indentation of if/then/else Task actions. The default is 4 spaces.
      - Fixed: Properties not showing the variable name.
      - Fixed: Project Properties and Taskernet information was not displaying for a specific Project.
      - Fixed: Don't display Task Properties if displaying Tasks that are not in any Profile.
      - Fixed: Underlining names caused extra blanks to be added to the names.
      - Fixed: Added appropriate spaces to deal with TaskerNet description formatting.
      - Fixed: Not picking up Tap Tap plugin Profile event.
      - Fixed: Added missing "AutoWear", "Locus Map" and "KWGT Custom Widget Maker" plugin Actions.
      - Fixed: Remove empty parameters from appearing in Task actions and extra spaces before commas
      - Changed: Continued Task actions are now indented properly underneath If/Else conditions
      - Changed: Optimized code

## [2.1.1] 2023-07-09

      - Fixed: Minor cosmetic issues with sample output and README file.
      - Fixed: Removed extraneous print color.

## [2.1.0] 2023-07-09

      - Added: Display Project/Profile/Task "properties" if the display detail level is 3.
      - Added: New runtime argument '-names {bold, highlight, underline, italicize}' to make all Project/Profile/Task/Scene 'names' display bold, highlighted, underlined and/or italicized.
      - Added: New runtime argument '-cHeading' to assign a color to the output heading lines.
      - Added: New runtime argument '-appearance' {system, light, dark} to switch between color themes.
      - Added: GUI: If a checkbox is selected or deselected, display the change in the message window.
      - Added: GUI: Colors for 'highlight' names, and for 'Heading'
      - Added: GUI: support new "names" bold/highlight/italicize/underline display options.
      - Changed: The GUI message box now shows all previous messages along with a new message at the bottom.
      - Fixed: If displaying the directory, some Project names incorrectly have an underscore embedded.
      - Fixed: Runtime argument "-restore" is not restoring all options correctly.
      - Fixed: Display level of 0 includes too much information.
      - Fixed: Cleaned up the README file.
      - Fixed: Default display detail level caused a program error.
      - Fixed: GUI color change resulted in two rather than a single notification.
      - Fixed: Output heading color was hard to see in light mode.
      - Fixed: Appearance mode not being saved correctly across sessions.
      - Fixed: Unit Test code was not handling program arguments properly.
      - Fixed: Setting the Action label color had no effect

## [2.0.10] 2023-07-24

      - Added: Support for new "Work Profile" Task Action and Profile State (Tasker version 6.2.9-rc)
      - Added: Added missing "Close After" sub-action on Pick Input Dialog Action
      - Changed: Display Grand Totals regardless of detail display level
      - Changed: If debug, redirect program abends (stack trace/error) to a debug log file
      - Fixed: Exit from GUI displays "Error" in printout when it is not an error.
      - Fixed: Under certain circumstances, fetching the backup XML file from the Android device not working
      - Fixed: Spurious indentation problems in output for Projects and Profiles
      - Fixed: Gracefully handle condition when Action/State/Event code not found
      - Fixed: The heading with Tasker and program versions was missing.

## [2.0.9] 2023-07-12

      -  Fixed: Rewrite directory code to eliminate problems with duplicate hyperlinks
      -  Fixed: "▶︎ Detail" still appearing if both -twisty and -directory options selected
      -  Fixed: When listing Tasks not called by any Profile, add a blank line first for legibility

## [2.0.8] 2023-07-11

      -  Fixed: Using both options "-directory" and "-twisty" together causes Task twisties to incorrectly appear as "▶︎ Detail"

## [2.0.7] 2023-07-09

      -  Added: New optional directory, via new runtime option "-directory"
      -  Added: a "Go to top" hotlink has been added to each Project line
      -  Fixed: Heading was displaying properly
      -  Changed: If the program crashes, provide a more graceful error message
      -  Changed: Removed the word "condition" from conditional statements...it is pretty obvious without stating it.

## [2.0.6] 2023-06-27

      -  Fixed: GUI use of the "Cancel" button is now properly recognized.
      -  Fixed: Fix Project/Scene indentation issue when using twisty
      -  Fixed: Removed extra blank link between twisties
      -  Fixed: Summary number of Tasks is for named Tasks only.
      -  Fixed: Summary count of unnamed Tasks included those under Scenes
      -  Changed: Total number of unnamed Tasks at the end (in red) removed since invalid
      -  Changed: Cleaned up the output HTML for slightly better reading/debugging

## [2.0.5] 2023-06-19

      - Fixed: Cancel button in GUI now recognized
      - Fixed: Project/Profile/Task name selection in GUI caused program error.
      - Fixed: GUI prompts twice for file if displaying by name

## [2.0.4] 2023-06-19

      - Added: summary totals of Profiles/Tasks under each Project if the display detail level is 3
      - Added: Profile "State" of Matter Light
      - Fixed: Event Sleeping missing arguments
      - Fixed: Don't allow Run from GUI if debug on and backup.xml file not found
      - Fixed: Help information regarding the display of a single Task and force the detail level to 3 (not 2)

## [2.0.3] 2023-06-13

      - Added: Task additional plug-ins mapped: AutoSpotify, AutoLaunch, AutoInput Actions V2, AutoBubbles, AutoContacts
      - Added: Add missing Scene elements
      - Added: Display Task's collision setting if detail = 3
      - Added: Display the backed-up device's screen resolution in the heading
      - Added: Support updated Profile HTTP Request
      - Added: new Task actions HTTP Response (deprecates HTTP GET/PUT/HEAD), Matter Light and Get Network Info (up to Tasker.6.2.5-beta)
      - Added: New Option "-backup" to fetch the Tasker backup file directly from the Android device.  Also available via the GUI via the new option: Get Backup from Device
      - Added: New option "-twisty" to display some details hidden by a twisty; click on twisty to display detail
      - Added: Display source backup file details right after the heading
      - Added: Display Scene and Scene's element's width and height, as well as that for sub-Scene (Layout) field
      - Fixed: catch possible program error processing Task actions if not mapped properly
      - Fixed: Gracefully handle new Tasker action items that have yet to be
      - Fixed: Show Scene "Display As" pull-down missing 'Activity, No Bar, No Status'
      - Fixed: In certain cases the Task's priority is not appearing.
      - Fixed: miscellaneous formatting and indentation errors
      - Changed: Restructured code for better performance
      - Changed: default display detail level is now 3 (highest level of detail)

## [1.3.5] 2023-05-15

      - Added: GUI "Cancel" button does not work.  Comment in the prompt notifies the user of this problem.
      - Added: If Profile has no name, then automatically display its condition(s)
      - Added: GUI single name for Project/Profile/Task now validates name entered before running.
      - Fixed: Program error in GUI when restoring settings.
      - Fixed: GUI restoring the settings does not display all settings restored in the message box.
      - Fixed: When a Task Action "continued" limit is reached, it was using the next Task's number
      - Fixed: Correct remaining garbage output HTML formatting
      - Fixed: Displaying Task action details for "detail" levels other than 3.

## [1.3.4] 2023-04-28

      - Added: GUI Rerun option to run multiple times until Exit (remains in GUI)
      - Fixed: If select "debug" mode in GUI, make sure backup.xml is in the current dir
      - Fixed: Error if end-of-file while migrating old settings file.  Now prints the error message that old settings are lost.
      - Fixed: Task Actions with "If x ~ <some trigger>" is not displaying the trigger due to  < >
      - Fixed: Action "Force Rotation" caused an indentation of all following Actions for the given Task
      - Changed: Moved Task's Priority into the same output line as Task, unless it has a Kid app
      - Changed: Moved all error handling to a common routine

## [1.3.3] 2023-04-17

      - Added: Additional error checking in the GUI
      - Fixed: Settings save/restore: replace pickle with JSON for security purposes.  The old settings file will be converted.
      - Fixed: Changed from the built-in XML tree to 'Defusxml' for improved security
      - Fixed: Changed exception handling to proper error types
      - Fixed: Corrected output formatting errors with improper fonts and character attributes
      - Changed: Code optimization for HTML colors and font

## [1.3.2] 2023-04-06: Maintenance Only

      - Added: Include the Map-Tasker version in the output title
      - Changed: default color for Profile conditions
      - Changed: eliminated colors in config.py...redundant
      - Fixed: Bypass extra Task information in the "Task not called by Profile" section
      - Fixed: cleaned up improperly formatted output due to spurious HTML tag
      - Fixed: Incorrectly formatted HTML
      - Fixed: Improved Taskernet description formatting
      - Fixed: Spacing on indented If/For segments
      - Added: More clearly identify Projects that have no Profiles

## [1.3.1] 2023-03-19

      - Added: The GUI Appearance mode change (Dark/Light) is now reflected in the output
      - Added: new color 'cTrailingComments' for comments at the end of the output
      - Changed: GUI message box widths extended for readability
      - Changed: Background color set to DarkBlue for better contrast
      - Fixed: Runtime color selection error for certain parameter formats
      - Fixed: Tasks not found in any Profile were not being listed at the end
      - Fixed: assigned comment color was not being used
      - Fixed: Action 'set clipboard' missing details
      - Fixed: List of Projects with no Tasks was repeating the same Project

## [1.3.0] 2023-03-11

      - Added: Support for unit testing (no user impact)
      - Added: Optionally display Tasker Preferences = runtime option '-preferences'
      - Changed: Optimized initialization code
      - Changed: Task(s) with no Profile will now be displayed under the Project it/they belong to
      - Fixed: Go To 'action' not showing the label to go to.

## [1.2.26] 2023-02-27

      - Added: New Task actions: Request Add Tile
      - Added: Support for new parameters in Set Quick Tile, Progress Dialog
      - Added: Display Project's/Task's Kid App info if 'details = 3'
      - Added: Display Profile/Task priority if details = 3
      - Added: Log now includes 'Error:' for program/functional errors

## [1.2.25] 2023-02-22

      - Fixed: Only the first (TAP/LONG TAP) Task in the Scene is displayed
      - Fixed: Scene Tasks for rectangle, web elements, and 'ITEM TAP' missing
      - Fixed: Corrected URL provided in 'Caveats' at the bottom of the output
      - Added: Display Scene elements

## [1.2.23] 2023-02-20

      - Fixed: GUI Restore not displaying 'file not found' in GUI
      - Added: GUI Restore changes display settings based on restored settings

## [1.2.22] 2023-02-17

      - Changed: Moved the code base to the src directory
      - Changed: Primary program renamed from 'main' to 'maptasker'

## [1.2.2-thru-1.2.21] 2023-02-17

       Added: Packaged for pip install

## [1.2.1] 2023-02-05

      - Updated for pip packaging
      - Fixed: GUI 'Restore Settings' not changing the colors from saved settings
      - Fixed: Bullet color not properly set in output
      - Changed: Simplified command line code
      - Added: Clarification on color argument options help by providing examples (-c)

## [1.2.0] 2023-02-04

      - Added:  Formal argument parser
      - Added:  Save runtime arguments to file and optionally restore them
      - Added: Messages provided in the GUI for the Reset button and the Color selection
      - Added: Check for valid hex digits for program argument color
      - Changed: Command Line Interface options have changed (see README)
      - Fixed: Option '-e' only recognized via GUI and not CLI
      - Changed: GUI Project/Profile/Task 'Name' buttons changed to radio buttons

## [1.1.1] 2023-01-27

      - Added:  Project/Profile Taskernet details optionally displayed (see option '-taskernet')
      - Added: '-e' option for the display "everything": Profile conditions, TaskerNet info and full details
      - Fixed: Project 'launch' Tasks are now properly displayed
      - Fixed: README runtime options not formatted properly
      - Fixed: Program error processing invalid color choice

## [1.1.0] 2023-01-23

      - Added:  Optional GUI front-end for runtime options
      - Added:  Sample images to README
      - Changed: Relocated called modules to subdirectory 'routines'
      - Changed: Main program top all lowercase: maptasker.py
      - Fixed: no longer producing log file if not in debug mode

## [1.0.1] 2023-01-03

      - Changed: Cleaned up the output HTML
      - Fixed: Removed extra comma at end of Task action

## 1.0.0 ## 2022-12-29

       Changed: Program rewrite for performance, level of detail and readability
       Changed: Removed word "Action" from output to remain consistent with Tasker
       Added: full package as a zip file (see README)
       Added: Support for 99% of Tasks, 90% of Plugins
       Added: Support for action *name* only (no Task action parameters).  See -d2 option
       Changed: The '-d2' display detail option is now the '-d3' option (see above change)
       Fixed: Several improperly reported Task actions

## 0.8.0 ## 2022-11-03

       Changed: Restructured code for better readability and performance
       Added: New option (-project='project name') to display a single Project, its Profiles and Tasks
       Added: Missing Plugin Actions: AutoTools Action Wait, Autotools Time, Autotools Json Read
       Fixed: Cleaned up several Task Actions
       Fixed: The background color option is not properly set
       Fixed: -task= option could result in multiple Tasks being displayed for the same Profile

## 0.7.0 ## 2022-10-26

       Changed: Restructured code for better readability
       Added: New option (-profile='profile name') to display a single Profile and its Tasks
       Changed: runtime option -p is now -profcon (display Profile conditions)
       Changed: runtime option -t='task_name' is now -task='task_name' (display a single Task)
       Fixed: Certain Tasks not being identified within Profile for the option to display a single Task
       Fixed: Not properly reporting bad arguments

## 0.6.7 ## 2022-10-17

       Added: additional Task actions recognized and more in-depth detail for some preexisting Actions
              Actions completed: Zoom
       Added: More details for some Actions Flash, Notify, Google Drive
       Added: Force continued Actions limit to avoid super large binary files from displaying
       Added: Orientation Profile 'State' as the condition
       Added: Dark mode in the user-defined variables Change: Converted lists to dictionaries for better performance
       Fixed: Changed logic to allow for output cleanup after Action details
       Fixed: Font corruption if the Action label contains HTML.  Try to maintain most of the HTML.
       Fixed: Invalid Project identified for Task ('...in Project xxx') if Task ID is a subset of Project's Tasks (e.g. '83' in '283')

## 0.6.6 ## 2022-10-06

       Added: Additional Task actions recognized and more in-depth detail for some preexisting Actions
              Actions completed: Settings, System, Tasks, Tasker, Variables
       Added: Optimized code for debug/testing mode
       Added: More details for some Actions Fixed: incorrect colors used if displaying specific Task
       Fixed: Not capturing all Action attributes if type is Int (integer)
       Fixed: Drop the final comma from Action details since nothing follows after the comma

## 0.6.5 ## 2022-09-27

       Added: Additional Task actions recognized
              Actions complete: Phone, Scenes
       Fixed: Incorrect indentation for Scene's Tasks and regular Tasks
       Fixed: Established a standard Action output format that will be used going forward
       Fixed: Eliminate extraneous print commands
       Fixed: Bug in Action, for which an integer value is stored in a variable
       Fixed: Not properly stripping all extraneous html from backup XML

## 6.4 Added: Additional Task actions recognized

              Actions complete: Media, Net
       Fixed: Single Task option -t='task' sometimes returns multiple Tasks by mistake

## 6.3 Added: Additional Task actions and Profile configurations recognized

       Actions complete: Google, Image, Input, Location
       Added: Start providing explicit detail for Actions
       Changed: Moved this change log to "Changelog.md".

## 6.2 Added: Additional Task actions and Profile configurations recognized

       Actions complete: Alert, App, Audio, Code, Display, File
       Added: prompt msgbox user to locate the file the first time the program is run
       Fixed: don't display Scenes if displaying a single Task
       Fixed: not always finding Task being searched for (-t='task_name')

## 6.1 Changed: Removed requirements for "easygui" and python-tk@3.9

       Added: Additional Task actions and Profile configurations recognized

## 6.0 Added: support for colors as arguments -c(type)=color_name type: Task/Profile/etc

       Added: Additional Task actions and Profile configurations recognized
       Fixed: code refinement for better performance
       Fixed: Action 'Turn Wifi' was not designated on/off/toggle
       Fixed: XML Actions with string 'Task' displaying in the wrong color
       Perform: converted if-then-else processes to Python 3.10's match case statements
       Fixed: deal with extra HTML tags in plugin data which caused corrupted output font
       Fixed: Go To Action had incorrect details
       Fixed: Single Task option -t not working properly
       Changed: Removed list output style (option -l)

## 5.2 Added: Additional Task actions and Profile configurations recognized

       Added: If the Profile condition is displayed, identify inverted conditions
       Added: Summary at end of all Projects with no Profiles
       Added: Recognition of the existence of a Launcher Task
       Fixed: Scene details not displaying for runtime option -d1 (default)
       Fixed: Eliminated Profile & Task ID numbers...only needed for debug
       Fixed: code with name of 'Task:' incorrectly caused Task color

## 5.1 Added: Additional Task actions and Profile configurations recognized

## 5.0 Added: Changed default font to monospace: Courier

       Added: Action details for Power Mode, Mobile Data, Autosync and Setup Quick Setting
       Added: Display Profile's condition (Time, State, Event, etc.) with option -p
       Added: If Task is Unnamed, display just the first Task for -d0 option (like Tasker)
       Added: identify the disabled Profiles
       Fixed: exit code 1 is due to a program error...corrected and added exit 6
       Fixed: some Scene-related Tasks were not being listed
       Fixed: Listing total unknown Tasks including those associated with Scenes
       Fixed: Changed 'Action: nn' to 'Action nn:'   (moved then colon)

## 4.3 Added: Support for more Action codes (e.g. plugin & other Task calls)

       Fixed: Variable Search Replace action value 2 was sometimes incorrect
       Fixed: Removed print output line for -t='task-name' option
       Fixed: Not displaying owning Project for Tasks not associated with a Profile
       Fixed: Invalid Tasks Not Found Count at the end, if -d0 or -d1 options

## 4.2 Fixed: Only display Scene Action detail for option -d2

       Added: Support for single Task detail only (option -t='Task Name Here')
       Fixed: missing detail in Actions Notify, Custom Settings, Input Dialog & Set Alarm
       Added: Details for plugin Actions
       Fixed: Unnamed/Anonymous Tasks output in the wrong (Green) color when should be Red
       Fixed: Remove 'Task ID: nnn' from output (of no benefit)

## 4.1 Fixed: The location of the output file is corrected to be the current folder in the msg box

       Fixed: If set / not set were reversed
       Added: Support for disabled Actions and Action conditions (If...)

## 4.0 Added: indentation support for if/then sequences

       Fixed: Action "End For or Stop" is just "End For"
       Added: Support for more Task Action codes
       Added: Action numbers

## 3.0 Added: display label if found for Task action(s)

       Added: Display entry vs exit Task type
       Added: Support for many more Task Action codes
       Added: Support for 3 levels of detail: none, unnamed Tasks only, all Tasks
              Replaced argument -s with -d0 (no actions) and -d2 (all Task actions
              Default is -d1: actions for unnamed/anonymous Tasks only)
       Fixed: Some Scenes with Long Tap were not capturing the Task
       Fixed: Projects with no Tasks were showing an incorrect Project name

## 2.1 Fixed: actions were not sorted properly

       Fixed: Stop action improperly reported as Else action
       Added: Support for more Task Action codes

## 2.0 Added output style (linear or bullet), colormap['bullet_color'] as global var

       Added detail mode (default) which can be turned off with option -s
       displaying unnamed Task's Actions

## 1.2 Added -v and -h arguments to display the program version and help

## 1.2 launch browser to display results

## 1.1 Added list of Tasks for which there is no Profile
