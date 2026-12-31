- Date & Sprint Phase: Dec 31, 2026 — Sprint 1A (s390x Baseline & Security Audit)
- Concept / Subsystem Touched: GCC Sanitizers on s390x (ld/libtsan) & Linux Socket Exposure (ss -tuln)
- Hypothesis / Expected Behavior: Both ASan and TSan link cleanly on Ubuntu 24.04 s390x; only SSH listens publicly after Datathon cleanup.
- Actual Observation & Raw Output: ASan OK; TSan failed at link time (cannot find -ltsan). ss -tuln showed only 0.0.0.0:22 / [::]:22 public; remaining ports bound to 127.0.0.x.
- Root Cause & Decision: Ubuntu 24.04 s390x omits libtsan -> use ASan + Valgrind on s390x CI and TSan on x86_64. Confirmed zero leftover Jupyter/Uvicorn exposure before daemonizing CI runner.
- 1-Sentence Interview Takeaway: Always probe architecture-specific toolchain limits and audit listening sockets (0.0.0.0 vs 127.0.0.1) before putting a remote Linux server into CI.

./run.sh vs systemd: Foreground shell dies on SSH disconnect (SIGHUP); systemd (enabled) is owned by PID 1, survives logout, and auto-starts on reboot.
--disableupdate: Upstream GitHub lacks official s390x binaries; pinning prevents broken auto-updates on Canonical's runner build.

- Date & Sprint Phase: Dec 31, 2026 — Sprint 1A (s390x Self-Hosted CI & Hardening)
- Concept / Subsystem Touched: systemd Daemons (svc.sh), GitHub Actions Threat Model, Big-Endian Verification (htonl)
- Hypothesis / Expected Behavior: Canonical's s390x runner (v2.339.1) stays online across SSH disconnects as a systemd unit and runs push-only C++20/ASan/UBSan checks natively on IBM z17.
- Actual Observation & Raw Output: Runner active under systemd (enabled, ~63.6M RAM) and survived an SSH Connection reset. Workflow verify-s390x passed in 4s on main, logging Machine type: 9175, z/VM 7.3.0, Big Endian, and passing the htonl + ASan/UBSan check.
- Root Cause & Decision: Pinned runner with --disableupdate (upstream GitHub has no official s390x binary); blocked fork-PR RCE via push/workflow_dispatch-only triggers + "Require approval for all external contributors"; committed scrubbed sysinfo.txt because Actions logs expire after 90 days.
- 1-Sentence Interview Takeaway: Daemonized self-hosted CI on non-x86 hardware requires pinning unofficial builds, eliminating pull_request RCE vectors on public repos, and committing raw telemetry to Git for permanent proof.
