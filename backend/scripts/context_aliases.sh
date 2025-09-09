# Source this file in your shell: `source backend/scripts/context_aliases.sh`

# Default to split files to match your workflow; change to BOTH if you want ACTIVE.md too
export ULOG_CTX_TARGET=${ULOG_CTX_TARGET:-split}

ctxd() { python3 backend/scripts/update_context.py discuss "$*" --target "$ULOG_CTX_TARGET"; }
ctxp() { python3 backend/scripts/update_context.py plan "$*" --target "$ULOG_CTX_TARGET"; }
ctxdo(){ python3 backend/scripts/update_context.py todo "$*" --target "$ULOG_CTX_TARGET"; }
ctxf() { python3 backend/scripts/update_context.py feedback "$*" --target "$ULOG_CTX_TARGET"; }
ctxs() { python3 backend/scripts/update_context.py summary "$*" --target "$ULOG_CTX_TARGET"; }
ctxi() { python3 backend/scripts/update_context.py issues "$*" --target "$ULOG_CTX_TARGET"; } 