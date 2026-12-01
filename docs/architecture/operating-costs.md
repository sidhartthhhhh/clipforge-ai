# Operating costs

Phase 0 requires no paid APIs or cloud services. Local CPU time, electricity, disk and
bandwidth are real costs. On an 8 GiB Mac, run one media worker and one optional native
model at a time; close heavy applications during image builds. Start with a 10 GiB media
budget and retain only useful artifacts. Database/media backups require additional space.

Future budget ledger tracks provider/model, operation key, estimated reservation, actual
usage and reconciliation. Monthly spending ceiling and daily upload caps are mandatory
before autopilot. A free provider tier is neither guaranteed nor a substitute for limits.
Unresolved: model sizes, retention, paid provider ceiling and storage migration threshold.
