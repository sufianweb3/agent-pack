# Setup instructions for Hermes

Set up the user's agent teams. Report the result of each step.

1. Clone `https://github.com/sufianweb3/agent-pack` into a folder that stays.
2. Read `install.sh`, `packs/hackathon/install.sh` and `packs/security/scripts/install_hermes.py`. Report anything unsafe and stop.
3. Run `bash install.sh` where `~/.hermes` is visible (the host, not a container). If your terminal cannot see it, give the user that one command.
4. Compare `config.snippet.yaml` with the current config and show the exact change before applying it.
5. Check tools: web search, browser, terminal, file, delegation, tts and cronjob. X access: `x_search` or the `xurl` skill. Report what is missing.
6. For the hackathon team install the dependencies listed in `packs/hackathon/SETUP.md` step 2.
7. Ask the user to run `hermes -p sentinel chat` himself and approve the policy hook. Never approve it for him.
8. Check `hermes skills list` and `hermes cron list`.
9. First tasks: `hx scan`, then `xscout: find new Web3 and AI hackathons`.

Needs from the user: portfolio and eligibility facts, past hackathon results and an X data source.
