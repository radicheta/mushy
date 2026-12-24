# whisper-guard

Restarts whisper when it lost its GPU, and starts it when it was stopped and
forgotten (30 min or more), but only with 3000 MiB of VRAM free. MUSHY-160.

An idle whisper holds no VRAM (MUSHY-33), so stopping it for a game only helps
during the 10 minutes after a boot, a restart or a voice note.

Runs as a user unit (no sudo; needs the docker group and linger):

    install -m755 whisper-guard.sh ~/.local/bin/whisper-guard
    cp whisper-guard.service whisper-guard.timer ~/.config/systemd/user/
    systemctl --user daemon-reload
    systemctl --user enable --now whisper-guard.timer

Log: `journalctl --user -u whisper-guard`
Keep whisper down on purpose: `systemctl --user stop whisper-guard.timer`
