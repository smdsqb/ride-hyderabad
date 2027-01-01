#!/bin/bash
# Linux bake for ride-hyderabad. Resumable, worktree-based, never touches the committed world.
set -Eeuo pipefail

SELF="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/$(basename "${BASH_SOURCE[0]}")"
REPO="$(cd "$(dirname "$SELF")/.." && pwd)"

BAKE_WORK="${BAKE_WORK:-$(dirname "$REPO")/ride-hyderabad-bake}"
DATA_RAW="${DATA_RAW:-$(dirname "$REPO")/raw}"
PYTHON="${PYTHON:-python3.13}"
UV="${UV:-uv}"

# Make paths absolute
[[ "$BAKE_WORK" != /* ]] && BAKE_WORK="$(pwd)/$BAKE_WORK"
[[ "$DATA_RAW" != /* ]] && DATA_RAW="$(pwd)/$DATA_RAW"

# Variables from outside are cleared: this script bakes HITEC City only.
unset HYD_AREA HYD_BUILD HYD_WORLD

NAME="hitec"
MODE="run"
FROM_STAGE=""
ONLY_STAGE=""
CHILD_STAGE=""

STAGES=(check worktree shims node venv osm overture dem sat chm heights bake compare)

usage() {
  cat <<EOF
Usage: $0 [--from STAGE | --only STAGE | --list | --status | --plan]

  --from STAGE       Resume from this stage (inclusive)
  --only STAGE       Run only this stage
  --list             Print stage names
  --status           Show which stages are done
  --plan             Show what each stage does
EOF
  exit 2
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --from) FROM_STAGE="$2"; shift 2 ;;
    --only) ONLY_STAGE="$2"; shift 2 ;;
    --list) MODE="list"; shift ;;
    --status) MODE="status"; shift ;;
    --plan) MODE="plan"; shift ;;
    --child-stage) CHILD_STAGE="$2"; MODE="child"; shift 2 ;;
    *) usage ;;
  esac
done

WT="$BAKE_WORK/$NAME"
STATE_DIR="$BAKE_WORK/.state/$NAME"

[[ "$MODE" == "list" ]] && { printf '%s\n' "${STAGES[@]}"; exit 0; }

log() { echo "[$(date +%H:%M:%S)] $*"; }

# Define output files for each fetch stage (one place to maintain)
get_fetch_outputs() {
  local stage="$1"
  local base="$DATA_RAW/$NAME"
  case "$stage" in
    osm)      echo "$base/osm_roads.json $base/osm_buildings.json $base/osm_land.json $base/osm_lines.json $base/osm_nodes.json $base/osm_routes.json" ;;
    overture) echo "$base/ov_building.json $base/ov_place.json" ;;
    dem)      echo "$base/dem_cop30.npz" ;;
    sat)      echo "$base/sat/s2_2026-12-13.npz" ;;
    chm)      echo "$base/chm/chm_v2.npz" ;;
    heights)  echo "$base/open_buildings/height_2023.npz" ;;
  esac
}

is_fetch_stage() {
  case "$1" in
    osm|overture|dem|sat|chm|heights) return 0 ;;
    *) return 1 ;;
  esac
}

# State directory (logs and summaries always stay here)
STATE_DIR="$BAKE_WORK/.state/$NAME"
# Done directory (fetch stages here, others in worktree)
done_dir() {
  if is_fetch_stage "$1"; then
    echo "$STATE_DIR"
  else
    echo "$WT/.run/bake-linux"
  fi
}

check_done() {
  local stage="$1"
  local dir=$(done_dir "$stage")
  local done_file="$dir/$stage.done"
  
  # Fetch stages: check .done AND output files exist
  if is_fetch_stage "$stage" && [[ -f "$done_file" ]]; then
    local outputs=$(get_fetch_outputs "$stage")
    for f in $outputs; do
      [[ -e "$f" ]] || return 1
    done
    return 0
  fi
  
  # Other stages: just check .done
  [[ -f "$done_file" ]]
}

needs_rerun() {
  local stage="$1"
  local dir=$(done_dir "$stage")
  local done_file="$dir/$stage.done"
  [[ ! -f "$done_file" ]] && return 0
  
  # Fetch stages are never stale if their outputs still exist
  if is_fetch_stage "$stage"; then
    return 1
  fi
  
  # Other stages are stale if any stage listed BEFORE them has a newer .done
  for s in "${STAGES[@]}"; do
    [[ "$s" == "$stage" ]] && break
    [[ "$s" == "check" || "$s" == "worktree" || "$s" == "shims" ]] && continue
    
    local other_dir=$(done_dir "$s")
    local other="$other_dir/$s.done"
    [[ -f "$other" && "$other" -nt "$done_file" ]] && return 0
  done
  return 1
}

run_child() {
  local stage="$1"
  local log_file="$STATE_DIR/$stage.log"
  local dir=$(done_dir "$stage")
  local done_file="$dir/$stage.done"
  local peak_file="$STATE_DIR/$stage.peak"
  local start_time=$(date +%s)
  
  log "START $stage"
  
  local child_args=(--child-stage "$stage")
  
  setsid bash "$SELF" "${child_args[@]}" > "$log_file" 2>&1 9>&- &
  CHILD_PID=$!
  
  # Monitor memory over entire process group
  (
    local peak=0
    while kill -0 "$CHILD_PID" 2>/dev/null; do
      local total=0
      # Use process group, not just children
      for p in $(pgrep -g "$CHILD_PID" 2>/dev/null); do
        local rss=$(awk '/^VmRSS:/{print $2}' "/proc/$p/status" 2>/dev/null || echo 0)
        total=$((total + rss))
      done
      [[ $total -gt $peak ]] && peak=$total
      echo "$peak" > "$peak_file" 9>&-
      sleep 1
    done
  ) 9>&- &
  MONITOR_PID=$!
  
  local rc=0
  wait "$CHILD_PID" || rc=$?
  
  kill "$MONITOR_PID" 2>/dev/null || true
  wait "$MONITOR_PID" 2>/dev/null || true
  
  local peak_kb=$(cat "$peak_file" 2>/dev/null || echo 0)
  local peak_mb=$((peak_kb / 1024))
  local end_time=$(date +%s)
  local elapsed=$((end_time - start_time))
  rm -f "$peak_file"
  
  if [[ $rc -eq 0 ]]; then
    log "OK $stage (peak ${peak_mb}MB)"
    echo "$(date +%Y-%m-%dT%H:%M:%S) $stage ${elapsed}s ${peak_mb}MB exit=0" >> "$STATE_DIR/summary.txt" 9>&-
    mkdir -p "$(dirname "$done_file")"
    touch "$done_file" 9>&-
    return 0
  else
    log "FAIL $stage (exit $rc)"
    echo "STAGE $stage FAILED (exit $rc)"
    echo "Peak memory: ${peak_mb}MB"
    echo "Last 20 lines:"
    tail -20 "$log_file" 9>&-
    echo "Log: $log_file"
    echo "Resume: $SELF --from $stage"
    echo "$(date +%Y-%m-%dT%H:%M:%S) $stage ${elapsed}s ${peak_mb}MB exit=$rc" >> "$STATE_DIR/summary.txt" 9>&-
    return $rc
  fi
}

plan_stage() {
  local stage="$1"
  local status="PENDING"
  
  if check_done "$stage"; then
    needs_rerun "$stage" && status="STALE" || status="DONE"
  fi
  
  printf "%-12s %-8s" "$stage" "$status"
  case "$stage" in
    check) echo ": node, curl, git, python3.13 or uv, zsh (hitec), disk, RAM" ;;
    worktree) echo ": git worktree add --detach $WT HEAD; ln -s $DATA_RAW/$NAME data/raw" ;;
    shims) echo ": create $WT/.run/shims/{caffeinate,df,cp,memory_pressure,shasum}" ;;
    node) echo ": cd $WT && npm ci" ;;
    venv) echo ": cd $WT && $PYTHON -m venv data/.venv && data/.venv/bin/pip install -r pipeline/requirements.txt contourpy==1.4.0" ;;
    osm) echo ": cd $WT && node tools/fetch-osm.mjs" ;;
    overture) echo ": cd $WT && data/.venv/bin/python pipeline/buildings_fetch_overture.py building place" ;;
    dem) echo ": cd $WT && data/.venv/bin/python pipeline/terrain_fetch.py" ;;
    sat) echo ": cd $WT && data/.venv/bin/python pipeline/terrain_sat.py" ;;
    chm) echo ": mkdir -p $DATA_RAW/$NAME/chm && cd $WT && data/.venv/bin/python tools/assets-veg-chm.py v2" ;;
    heights) echo ": cd $WT && data/.venv/bin/python pipeline/buildings_fetch_heights.py" ;;
    bake) echo ": cd $WT && PATH=$WT/.run/shims:\$PATH zsh tools/bake-next.sh from ground" ;;
    ground) echo ": cd $WT && data/.venv/bin/python pipeline/bake_ground.py" ;;
    houses) echo ": cd $WT && data/.venv/bin/python pipeline/bake_buildings.py" ;;
    compare) echo ": compare $WT/public/world with $REPO/public/world" ;;
  esac
}

# Child mode
if [[ "$MODE" == "child" ]]; then
  set -Eeuo pipefail
  
  case "$CHILD_STAGE" in
    check)
      missing=()
      command -v node >/dev/null || missing+=("node (apt install nodejs or nvm install 24)")
      
      if command -v node >/dev/null; then
        node_ver=$(node --version | sed 's/^v//' | cut -d. -f1)
        [[ $node_ver -lt 24 ]] && missing+=("node 24 or higher (have $node_ver, nvm install 24)")
      fi
      
      command -v curl >/dev/null || missing+=("curl (apt install curl)")
      command -v git >/dev/null || missing+=("git (apt install git)")
      
      if [[ ! -x "$PYTHON" ]] && ! command -v "$PYTHON" >/dev/null && ! command -v "$UV" >/dev/null; then
        missing+=("python3.13 or uv (apt install python3.13 or curl -LsSf https://astral.sh/uv/install.sh | sh)")
      fi
      
      if ! command -v zsh >/dev/null; then
        missing+=("zsh (apt install zsh)")
      fi
      
      # Test that folders are writable
      mkdir -p "$DATA_RAW" "$BAKE_WORK" 2>/dev/null || missing+=("cannot create $DATA_RAW or $BAKE_WORK")
      
      [[ -d "$DATA_RAW" ]] && [[ ! -w "$DATA_RAW" ]] && missing+=("$DATA_RAW is not writable")
      [[ -d "$BAKE_WORK" ]] && [[ ! -w "$BAKE_WORK" ]] && missing+=("$BAKE_WORK is not writable")
      
      if [[ ${#missing[@]} -gt 0 ]]; then
        echo "Missing or broken:"
        printf '  %s\n' "${missing[@]}"
        exit 1
      fi
      
      df -k "$DATA_RAW" 2>/dev/null | awk 'NR==2{printf "DATA_RAW: %.0fGB free\n", $4/1024/1024}'
      df -k "$BAKE_WORK" 2>/dev/null | awk 'NR==2{printf "Work folder: %.0fGB free\n", $4/1024/1024}'
      awk '/MemAvailable/{printf "RAM: %.0fGB available\n", $2/1024/1024}' /proc/meminfo
      ;;
    worktree)
      mkdir -p "$(dirname "$WT")" "$DATA_RAW/$NAME"
      
      if [[ -d "$WT" ]]; then
        # Check if it's a valid git worktree
        if git -C "$WT" rev-parse --git-dir >/dev/null 2>&1; then
          wt_commit=$(git -C "$WT" rev-parse HEAD 2>/dev/null || echo "")
          head_commit=$(git -C "$REPO" rev-parse HEAD)
          if [[ "$wt_commit" != "$head_commit" ]]; then
            echo "Error: worktree at $WT is at $wt_commit, not HEAD $head_commit"
            echo "To fix: git -C $REPO worktree remove --force $WT"
            echo "The raw data in $DATA_RAW/$NAME is kept."
            exit 1
          fi
        else
          echo "Error: $WT exists, but it is not a git worktree. Move it away, or set BAKE_WORK to another folder."
          exit 1
        fi
      else
        git -C "$REPO" worktree add --detach "$WT" HEAD
      fi
      
      # data/raw must be a symlink, not a real folder
      if [[ -L "$WT/data/raw" ]]; then
        ln -sfn "$DATA_RAW/$NAME" "$WT/data/raw"
      elif [[ -e "$WT/data/raw" ]]; then
        echo "Error: $WT/data/raw is a real folder, not a symlink. Remove it and try again."
        exit 1
      else
        mkdir -p "$WT/data"
        ln -s "$DATA_RAW/$NAME" "$WT/data/raw"
      fi
      ;;
    shims)
      mkdir -p "$WT/.run/shims"
      cd "$WT/.run/shims"
      
      echo '#!/bin/bash' > caffeinate
      echo 'exec /bin/true' >> caffeinate
      chmod +x caffeinate
      
      cat > df <<'SHIM'
#!/bin/bash
if [[ "$1" == "-g" ]]; then
  exec /bin/df -k "${@:2}" | awk 'NR==1{print $1, $2, $3, $4} NR>1{printf "%s %s %s %.0f\n", $1, $2, $3, $4/1024/1024}'
else
  exec /bin/df "$@"
fi
SHIM
      chmod +x df
      
      cat > cp <<'SHIM'
#!/bin/bash
args=()
for a in "$@"; do
  if [[ "$a" =~ ^-[A-Za-z]+$ ]] && [[ "$a" == *c* ]]; then
    a="${a//c/}"
    [[ -n "$a" && "$a" != "-" ]] && args+=("$a")
  else
    args+=("$a")
  fi
done
exec /bin/cp "${args[@]}"
SHIM
      chmod +x cp
      
      cat > memory_pressure <<'SHIM'
#!/bin/bash
mem_total=$(awk '/MemTotal/{print $2}' /proc/meminfo)
mem_avail=$(awk '/MemAvailable/{print $2}' /proc/meminfo)
echo "System-wide memory free percentage: $(( mem_avail * 100 / mem_total ))%"
SHIM
      chmod +x memory_pressure
      
      command -v shasum >/dev/null || {
        echo '#!/bin/bash' > shasum
        echo 'exec /usr/bin/sha1sum "$@"' >> shasum
        chmod +x shasum
      }
      ;;
    node) cd "$WT"; npm ci ;;
    venv)
      cd "$WT"
      mkdir -p data
      if command -v "$PYTHON" >/dev/null || [[ -x "$PYTHON" ]]; then
        "$PYTHON" -m venv data/.venv
        data/.venv/bin/pip install --upgrade pip
        data/.venv/bin/pip install -r pipeline/requirements.txt
        data/.venv/bin/pip install contourpy==1.4.0
      else
        "$UV" venv --python 3.13 data/.venv
        "$UV" pip install --python data/.venv/bin/python -r pipeline/requirements.txt
        "$UV" pip install --python data/.venv/bin/python contourpy==1.4.0
      fi
      data/.venv/bin/python -c "import certifi, duckdb, mapbox_earcut, numpy, PIL, pyproj, scipy, shapely, triangle, contourpy"
      ;;
    osm)
      cd "$WT"
      node tools/fetch-osm.mjs
      for layer in roads buildings land lines nodes; do
        f="$DATA_RAW/$NAME/osm_${layer}.json"
        [[ ! -f "$f" ]] && { echo "Missing: $f"; exit 1; }
        node -e "JSON.parse(require('fs').readFileSync('$f'))" || { echo "Invalid: $f"; exit 1; }
      done
      ;;
    overture)
      cd "$WT"
      data/.venv/bin/python pipeline/buildings_fetch_overture.py building place
      [[ -f "$DATA_RAW/$NAME/ov_building.json" && -f "$DATA_RAW/$NAME/ov_place.json" ]] || { echo "Missing ov files"; exit 1; }
      ;;
    dem)
      cd "$WT"
      data/.venv/bin/python pipeline/terrain_fetch.py
      [[ -f "$DATA_RAW/$NAME/dem_cop30.npz" ]] || { echo "Missing dem_cop30.npz"; exit 1; }
      ;;
    sat)
      cd "$WT"
      data/.venv/bin/python pipeline/terrain_sat.py
      [[ -f "$DATA_RAW/$NAME/sat/s2_2026-12-13.npz" ]] || { echo "Missing s2_2026-12-13.npz"; exit 1; }
      ;;
    chm)
      cd "$WT"
      mkdir -p "$DATA_RAW/$NAME/chm"
      data/.venv/bin/python tools/assets-veg-chm.py v2
      [[ -f "$DATA_RAW/$NAME/chm/chm_v2.npz" ]] || { echo "Missing chm_v2.npz"; exit 1; }
      ;;
    heights)
      cd "$WT"
      data/.venv/bin/python pipeline/buildings_fetch_heights.py
      [[ -f "$DATA_RAW/$NAME/open_buildings/height_2023.npz" ]] || { echo "Missing height_2023.npz"; exit 1; }
      ;;
    bake)
      cd "$WT"
      export PATH="$WT/.run/shims:$PATH"
      resume="ground"
      
      if [[ -f .run/bake-next/log.txt ]]; then
        log_mtime=$(stat -c %Y .run/bake-next/log.txt)
        fetch_newer=0
        for fetch in osm overture dem sat chm heights; do
          fetch_dir=$(done_dir "$fetch")
          if [[ -f "$fetch_dir/$fetch.done" ]]; then
            fetch_mtime=$(stat -c %Y "$fetch_dir/$fetch.done")
            [[ $fetch_mtime -gt $log_mtime ]] && fetch_newer=1 && break
          fi
        done
        
        if [[ $fetch_newer -eq 0 ]]; then
          # Find the last section marker, then find last FAILED line after it
          resume=$(awk -v default="ground" '
            /---- bake-next/ { section_start = NR; last_failed = "" }
            section_start && /FAILED/ { last_failed = $2 }
            END { print (last_failed && section_start) ? last_failed : default }
          ' .run/bake-next/log.txt)
        fi
      fi
      
      zsh tools/bake-next.sh from "$resume"
      ;;
    compare)
      cd "$WT"
      report="$STATE_DIR/compare.txt"
      echo "Comparing public/world" > "$report"
      diff_list="$STATE_DIR/diff_list.txt"
      mkdir -p "$STATE_DIR"
      : > "$diff_list"
      
      same=0; changed=0; missing=0; new=0
      if [[ -d "$REPO/public/world" && -d public/world ]]; then
        while IFS= read -r f; do
          rel="${f#"$REPO"/public/world/}"
          if [[ ! -f "public/world/$rel" ]]; then
            missing=$((missing + 1))
            printf '%s\n' "$rel" >> "$diff_list"
          elif ! cmp -s "$f" "public/world/$rel"; then
            changed=$((changed + 1))
            printf '%s\n' "$rel" >> "$diff_list"
          else
            same=$((same + 1))
          fi
        done < <(find "$REPO/public/world" -type f)
        
        while IFS= read -r f; do
          rel="${f#public/world/}"
          if [[ ! -f "$REPO/public/world/$rel" ]]; then
            new=$((new + 1))
            printf '%s\n' "$rel" >> "$diff_list"
          fi
        done < <(find public/world -type f)
      fi
      
      LC_ALL=C sort -o "$diff_list" "$diff_list"
      
      echo "Same: $same, Changed: $changed, Missing: $missing, New: $new" >> "$report"
      echo >> "$report"
      echo "Changed files by folder:" >> "$report"
      if [[ -s "$diff_list" ]]; then
        awk -F/ 'NF>1{print $1} NF==1{print "(root)"}' "$diff_list" | LC_ALL=C sort | uniq -c | awk '{print $1, $2}' >> "$report"
      else
        echo "(none)" >> "$report"
      fi
      echo >> "$report"
      echo "Changed outside HITEC City:" >> "$report"
      if [[ -s "$diff_list" ]]; then
        grep '^areas/' "$diff_list" >> "$report" || echo "(none)" >> "$report"
      else
        echo "(none)" >> "$report"
      fi
      echo >> "$report"
      echo "Changed tiles shared with another area:" >> "$report"
      if [[ -s "$diff_list" ]]; then
        node -e '
          const fs = require("fs");
          const areasPath = process.argv[2];
          const areas = JSON.parse(fs.readFileSync(areasPath, "utf8"));
          const diffList = process.argv[1];
          const lines = fs.readFileSync(diffList, "utf8").split("\n").filter(Boolean);
          
          const changedTiles = lines.map(line => {
            const m = line.match(/^(ground|paint|surf)\/t_(-?\d+)_(-?\d+)\.bin$/);
            if (!m) return null;
            return { layer: m[1], i: parseInt(m[2]), j: parseInt(m[3]) };
          }).filter(Boolean);
          
          const shared = new Set();
          
          for (const tile of changedTiles) {
            // Tile t_i_j covers x: [i*256, (i+1)*256), z: [j*256, (j+1)*256)
            const tileX0 = tile.i * 256;
            const tileX1 = (tile.i + 1) * 256;
            const tileZ0 = tile.j * 256;
            const tileZ1 = (tile.j + 1) * 256;
            
            // Count how many areas this tile overlaps with
            let areaCount = 0;
            for (const area of areas.areas) {
              const [x0, z0, x1, z1] = area.box;
              if (tileX0 < x1 && tileX1 > x0 && tileZ0 < z1 && tileZ1 > z0) {
                areaCount++;
              }
            }
            
            // If tile is in more than one area, it is shared
            if (areaCount > 1) {
              const key = tile.layer + "/t_" + tile.i + "_" + tile.j + ".bin";
              shared.add(key);
            }
          }
          
          if (shared.size > 0) {
            Array.from(shared).sort().forEach(s => console.log(s));
          } else {
            console.log("(none)");
          }
        ' "$diff_list" "$REPO/src/core/areas.json" >> "$report"
      else
        echo "(none)" >> "$report"
      fi
      echo >> "$report"
      echo "Sizes:" >> "$report"
      du -sh public/world/* 2>/dev/null | sed 's|public/world/||' >> "$report" || echo "(none)" >> "$report"
      rm -f "$diff_list"
      ;;
    *) echo "Unknown stage: $CHILD_STAGE"; exit 2 ;;
  esac
  exit 0
fi

if [[ "$MODE" == "plan" ]]; then
  echo "Area: HITEC City"
  echo "Name: $NAME"
  echo "Worktree: $WT"
  echo
  printf "%-12s %-8s %s\n" "STAGE" "STATUS" "COMMAND"
  printf "%-12s %-8s %s\n" "-----" "------" "-------"
  for stage in "${STAGES[@]}"; do
    plan_stage "$stage"
  done
  exit 0
fi

if [[ "$MODE" == "status" ]]; then
  echo "Area: HITEC City"
  echo "Name: $NAME"
  echo "Worktree: $WT"
  echo
  for stage in "${STAGES[@]}"; do
    if check_done "$stage"; then
      needs_rerun "$stage" && echo "$stage: STALE" || echo "$stage: DONE"
    else
      echo "$stage: PENDING"
    fi
  done
  exit 0
fi

# Validate --only and --from before running
if [[ -n "$ONLY_STAGE" ]]; then
  found=0
  for s in "${STAGES[@]}"; do
    [[ "$s" == "$ONLY_STAGE" ]] && found=1 && break
  done
  [[ $found -eq 0 ]] && { echo "Error: unknown stage '$ONLY_STAGE' for this mode"; exit 2; }
  TO_RUN=("$ONLY_STAGE")
elif [[ -n "$FROM_STAGE" ]]; then
  found=0
  for s in "${STAGES[@]}"; do
    [[ "$s" == "$FROM_STAGE" ]] && found=1 && break
  done
  [[ $found -eq 0 ]] && { echo "Error: unknown stage '$FROM_STAGE' for this mode"; exit 2; }
  
  TO_RUN=()
  started=0
  for stage in "${STAGES[@]}"; do
    [[ "$stage" == "$FROM_STAGE" ]] && started=1
    [[ $started -eq 1 ]] && TO_RUN+=("$stage")
  done
else
  TO_RUN=("${STAGES[@]}")
fi

log "Bake-linux: HITEC City ($NAME)"
log "Stages: ${TO_RUN[*]}"

mkdir -p "$BAKE_WORK"
LOCK="$BAKE_WORK/.lock"
exec 9>"$LOCK"
flock -n 9 || { echo "Another bake is running"; exit 1; }

mkdir -p "$STATE_DIR"
CHILD_PID=""
MONITOR_PID=""
cleanup() {
  echo "Interrupted"
  [[ -n ${CHILD_PID:-} ]] && kill -TERM -- -"$CHILD_PID" 2>/dev/null
  [[ -n ${MONITOR_PID:-} ]] && kill "$MONITOR_PID" 2>/dev/null
  exit 130
}
trap cleanup INT TERM

for stage in "${TO_RUN[@]}"; do
  # Check and worktree always run (never skip)
  if [[ "$stage" == "check" || "$stage" == "worktree" ]]; then
    rm -f "$(done_dir "$stage")/$stage.done"
    run_child "$stage" || exit 1
    continue
  fi
  
  # Skip if done and not stale
  if [[ -z "$FROM_STAGE" && -z "$ONLY_STAGE" ]] && check_done "$stage" && ! needs_rerun "$stage"; then
    log "SKIP $stage"
    continue
  fi
  
  rm -f "$(done_dir "$stage")/$stage.done"
  run_child "$stage" || exit 1
done

log "All stages complete"