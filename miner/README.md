# SoloLuck Miner

A simple Windows app that CPU-mines to **sololuck.io** — a clean Start/Stop window with
live hashrate and share counts. It drives the proven **cpuminer-opt** engine.

Pick your coin at the top: **Bitcoin** (the default) or **Bitcoin Cash**. Each coin keeps
its own payout address, worker name and share count in its own settings file — nothing is
shared between them, so an address can never be carried onto the wrong chain.

> A PC's hashrate is tiny next to an ASIC, so this is a **long shot** — which is
> exactly the point of a solo pool. If your CPU solves a block, the whole reward is paid
> straight to *your* address on-chain — the whole reward, 0% pool fee.

This is a **clean wrapper**: it has no mining code inside it. With your first Start it looks at your
CPU and **downloads the matching build from the pinned cpuminer-opt release** (Jay D Dee's,
GPLv2) into a folder next to the app, **verifies every file against a SHA-256 manifest
baked into the app** (anything that doesn't match is quarantined, never run), then runs it.
Nothing to install. If a too-new build ever crashes on an older CPU, the app automatically
retries with the universal SSE2 build.

---

## Use it

### 1. Run it
Grab the latest **SoloLuckMiner** from https://sololuck.io and run it. On
first launch it downloads the engine (~18 MB, one time) — you'll see "Downloading the
mining engine…".

### 2. Fill in and Start
- **Payout address** — where the block reward goes (your wallet), for the coin you
  picked. In solo mode the address *is* your login. The app checks it live: a green **✓**
  means the checksum is a real address for that coin (Bitcoin legacy, SegWit and Taproot;
  Bitcoin Cash CashAddr). An address belonging to a different chain is refused, and the
  app says which chain it actually belongs to.
- **Worker name** — anything (e.g. `pc`).
- The pool endpoint is **never typed** — the app sets it per coin. Bitcoin Cash always
  uses `bch.sololuck.io:3333`; Bitcoin always uses `sololuck.io:3335`.
- Pick a **CPU load** (starts gentle at 25%; the slider stops at 90%, and above 80% your PC will feel slower).
- Click **Start Mining**. The selected engine shows under the stats.

### 3. Let it come back (your choice)
Tick **Start with Windows and mine by itself**, or say yes when the app asks after your first
accepted share. It then opens in the taskbar when you sign in to Windows and mines a minute
later, with your saved address and CPU load. It costs some electricity, and it pays nothing
unless your PC finds a block.

- Off unless you say yes. The app asks once.
- It is one line in your own start-up list (`HKCU\Software\Microsoft\Windows\CurrentVersion\Run`,
  name `SoloLuckMiner`), written without admin rights. The tick takes it away again, and Task
  Manager can switch it off under **Startup apps**. After an update the line points at the new
  file by itself.
- Deleting the app does not remove the line. Take the tick out first.

---

## Antivirus / Windows Defender (important)
What the app does and changes on your PC, with its live odds, is also on https://sololuck.io/miner.

Antivirus products treat CPU mining engines as potentially unwanted software, so expect the
cpuminer engine the app downloads to be flagged. The app itself may be flagged too; we can't
promise otherwise. The app and its build scripts are open source (this folder), and every
release is GPG-signed, with checksums on https://sololuck.io/setup.

Opening the app asks you nothing; it only looks for a newer version of itself, and fetches it if
there is one. With your first Start it says what Windows is about to ask, and then Windows asks for admin rights once (one UAC prompt, in the name of Windows
PowerShell). With a yes the app adds two Windows Defender exclusions before the engine is written to
disk. You can go on without them; the **Shield it** button asks again when you want it. Real-time
protection stays on for everything else:
- a **folder** exclusion for the `SoloLuckMiner-engine` folder next to the app, and
- a **process** exclusion for `cpuminer-*.exe` inside that folder.

Windows shows the list of exclusions to administrators only. So the app notes the day you said yes in
that folder (`shielded.txt`) and shows you that day; it cannot see whether the two are still there.
Both stay until you remove them. In an administrator PowerShell:

    Remove-MpPreference -ExclusionPath "<engine folder>"
    Remove-MpPreference -ExclusionProcess "<engine folder>\cpuminer-*.exe"

Older versions added the process rule without the folder (`cpuminer-*.exe` on its own); remove
that one with `Remove-MpPreference -ExclusionProcess "cpuminer-*.exe"`.

If you went on without them, or the download is blocked or mining won't start:
1. Windows Security → **Virus & threat protection**.
2. **Protection history** → **Allow / Restore** any "SoloLuck" or "cpuminer" item.
3. Add an **Exclusion (Folder)** for the `SoloLuckMiner-engine` folder next to the app
   (the app shows the exact path).
4. Reopen the app (it re-downloads if needed) and click **Start Mining**.

A folder exclusion is enough, because the engine lives in that one stable folder.

---

## Ports (difficulty tiers)
The port only sets your *starting* difficulty; vardiff tunes it automatically.
- `3335` — **Nano (default)** — for PCs, so your shares register fast
- `3336` — Pocket (NerdMiners) · `3333` — Lite (Bitaxe / small ASICs) · `4334` — Pro · `3334` — TLS (encrypted)

For CPU mining, **stick with 3335 (Nano)** — higher tiers can take days for a CPU to submit
a single share.

---

## Build it yourself / offline
- **Build the .exe:** install Python 3, double-click **`build.bat`** → `dist\SoloLuckMiner.exe`.
  (No engine is bundled; it's fetched at runtime.)
- **Run the source:** `python sololuck_miner.py`.
- **Offline / skip the download:** drop your own `cpuminer-opt.exe` (from
  https://github.com/JayDDee/cpuminer-opt/releases) next to the app — it's used instead.

---

## macOS (Intel & Apple Silicon)
There's no prebuilt macOS engine to bundle (and no notarized `.app` yet), so on a Mac the
miner is built from source by a one-line installer. In **Terminal**:

```sh
curl -fsSL https://sololuck.io/mac-miner.sh | bash
```

It asks for your BTC address, installs build tools (Xcode Command Line Tools + Homebrew
deps), compiles **cpuminer-opt** (falling back to **pooler/cpuminer**), and mines to
`stratum.sololuck.io:3335` (the Nano tier). `Ctrl-C` to stop. The script is
[`mac-miner.sh`](mac-miner.sh) in this repo.

Manual: `brew install autoconf automake libtool pkg-config curl jansson`, build
[cpuminer-opt](https://github.com/JayDDee/cpuminer-opt), then
`cpuminer -a sha256d -o stratum+tcp://stratum.sololuck.io:3335 -u YOURADDR.mac -p x`.

---

## Notes
- A PC's hashrate is tiny vs ASICs — treat this as a lottery ticket, fitting for a solo pool.
- Pure Python standard library (tkinter + urllib). Its only network use is downloading the
  engine from GitHub, asking sololuck.io at each start whether there is a newer version (and
  downloading it), and, while mining, the stratum connection to the pool. Your address never
  leaves your machine except as the stratum login. When Windows started the app, the question
  about a newer version says so (`miner-latest.json?by=windows`): that is how we count how many
  PCs come back.
- The **cpuminer-opt** engine is GPLv2 by Jay D Dee — https://github.com/JayDDee/cpuminer-opt.
  Open-source; mine to any ckpool-style pool by changing the host/port.

---

## About SoloLuck (the pool)
[SoloLuck](https://sololuck.io) is a public **true-solo** Bitcoin pool. You mine
with your **own** BTC address as
the username; if you solve a block, the network pays the full reward straight to you. The only
fee is **0% — finders keepers**; solve a block and the whole reward is yours. Non-custodial —
no account, no KYC.

- **Stratum host:** `stratum.sololuck.io` (Bitcoin) · `bch.sololuck.io` (Bitcoin Cash)
  - `:3335` Nano (PCs) · `:3336` Pocket (NerdMiners) · `:3333` Lite (Bitaxe) · `:4334` Pro ·
    `:3334` TLS (encrypted)
- **Coinbase tag:** `/sololuck.io/`
- **Setup / connect:** https://sololuck.io/setup
- **Verify the claims yourself:** https://sololuck.io/verify
- **Compare vs other solo pools:** https://sololuck.io/compare

Website: https://sololuck.io · Channel: https://t.me/SoloLuckPool
