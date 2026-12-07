import os
from collections import defaultdict

MAX_PASSES = 8


def file_dir(path):
	return os.path.dirname(str(path).replace("\\", "/")).strip("/")


def build_vendoring_map(occurrences, is_own_path, pick_origin, log=print):
	functions = defaultdict(set)          # (repo, path, name) -> TLSHes over all versions
	may_be_own = set()
	for occ in occurrences:
		key = (occ["repo"], occ["path"], occ["function_name"])
		functions[key].add(occ["tlsh"])
		if is_own_path(occ):
			may_be_own.add(key)

	functions_of_file = defaultdict(list)
	for key in functions:
		functions_of_file[(key[0], key[1])].append(key)
	files_of_dir = defaultdict(list)
	for repo, path in functions_of_file:
		d = file_dir(path)
		if d:
			files_of_dir[(repo, d)].append(path)

	vendoring_map = {}
	for pass_no in range(1, MAX_PASSES + 1):
		copied = {(repo, path) for entry_key, entry in vendoring_map.items() for repo in [entry_key[0]] for path in entry["files"]}
		owners = defaultdict(set)         # TLSH -> components holding it as own code
		for key in may_be_own:
			if (key[0], key[1]) not in copied:
				for tlsh in functions[key]:
					owners[tlsh].add(key[0])

		new_map = {}
		for (repo, d), paths in files_of_dir.items():
			common = None                 # components every shared function of D is identical to
			shared_tlshes = set()
			files_with_shared = []
			whole_files = defaultdict(list)
			for path in paths:
				file_holders = None       # components holding every function of the file
				has_shared = False
				for key in functions_of_file[(repo, path)]:
					holders = set().union(*(owners.get(t, set()) for t in functions[key])) - {repo}
					file_holders = holders if file_holders is None else file_holders & holders
					if holders:
						has_shared = True
						common = holders if common is None else common & holders
						shared_tlshes.update(t for t in functions[key] if owners.get(t, set()) - {repo})
				if has_shared:
					files_with_shared.append(path)
				for comp in file_holders or ():
					whole_files[comp].append(path)
			candidates = {comp for comp in (common or ()) if whole_files[comp]}
			if not candidates:
				continue
			origin = pick_origin(candidates | {repo}, shared_tlshes)
			if origin == repo:
				continue
			new_map[(repo, d)] = {
				"origin": origin,
				"whole_files": sorted(whole_files[origin]),
				"files": set(files_with_shared),
			}
		log(f"[+] vendoring map pass {pass_no}: {len(new_map)} directories")
		stable = {k: (v["origin"], frozenset(v["files"])) for k, v in new_map.items()} == \
			{k: (v["origin"], frozenset(v["files"])) for k, v in vendoring_map.items()}
		vendoring_map = new_map
		if stable:
			break
	return vendoring_map


def origin_for_file(vendoring_map, repo, path):
	d = file_dir(path)
	entry = vendoring_map.get((repo, d)) if d else None
	if entry is not None and path in entry["files"]:
		return d, entry
	return None
