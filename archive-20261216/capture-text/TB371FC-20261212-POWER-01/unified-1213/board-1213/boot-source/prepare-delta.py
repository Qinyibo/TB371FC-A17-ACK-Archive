from pathlib import Path
import difflib, subprocess
src = Path("../../bootctrl-caf-846dfb0")
ver = "846dfb0652cc142e1783cbe085783527bbe4a190"
def get(name):
    return subprocess.check_output(["git", "-C", str(src), "show", ver + ":" + name]).decode()
def emit(name, old, new):
    h = difflib.unified_diff(old.splitlines(True), new.splitlines(True), "a/"+name,"b/"+name)
    return ''.join('\n' if line == ' \n' else line for line in h)
h = "gpt-utils/gpt-utils.h"
q = "1.1/libboot_control_qti/libboot_control_qti.cpp"
msg = "TB371FC: retain the C208 A/B attribute and UFS swap lists in firmware order.\n\n"
msg += "Use the board GPT implementation exclusively. Do not initialize misc at\nservice startup or infer slot A from a failed suffix or block lookup.\n\n"
old = get(h)
s = old.splitlines(True)
new = ''.join(s[:84]+["// TB371FC C208 has 33 swap names and 39 A/B names. Keep both in order.\n"]+s[84:87]+s[89:115]+s[87:89]+s[115:117]+['\t"cpucp"\n']+s[153:])
msg += emit(h,old,new)
old=get(q)
rows=old.splitlines(True)
def replace(start,end,source=""):
    rows[start-1:end]=[source]+[""]*(end-start)
for start,end in [(56,56),(59,59),(90,91),(93,93),(556,583),(596,630),(724,726),(745,761)]:
    replace(start,end)
replace(97,97,"static constexpr unsigned kMaxNumSlots = ARRAY_SIZE(slot_suffix_arr) - 1;\n")
replace(138,139,"\t\treturn errno == ENOENT ? PARTITION_MISSING : PARTITION_STAT_ERROR;\n")
replace(149,149,"\t\treturn PARTITION_STAT_ERROR;\n")
replace(151,151,"\treturn S_ISBLK(st.st_mode) ? PARTITION_FOUND : PARTITION_STAT_ERROR;\n")
replace(276,276,"\tif (num_slots != kMaxNumSlots || slot >= num_slots) {\n")
replace(487,554,r'''bool bootcontrol_init()
{
	// This device boots from Qualcomm UFS. Virtual A/B metadata belongs
	// to the snapshot API only. Registration must not write to misc.
	return get_number_slots() == kMaxNumSlots && get_current_slot() < kMaxNumSlots;
}

unsigned get_number_slots()
{
	if (stat_block_device(BOOTDEV_DIR "/boot_a") != PARTITION_FOUND ||
	    stat_block_device(BOOTDEV_DIR "/boot_b") != PARTITION_FOUND) {
		ALOGE("Both boot partitions must be present");
		return UINT_MAX;
	}
	return kMaxNumSlots;
}

unsigned get_current_slot()
{
	char suffix[PROPERTY_VALUE_MAX];
	if (property_get(BOOT_SLOT_PROP, suffix, nullptr) > 0) {
		for (unsigned i = 0; i < kMaxNumSlots; ++i) {
			if (!strcmp(suffix, slot_suffix_arr[i]))
				return i;
		}
	}
	ALOGE("Missing or invalid boot slot suffix");
	return UINT_MAX;
}

''')
replace(584,585,"\tconst unsigned cur_slot = get_current_slot();\n\tif (boot_control_check_slot_sanity(cur_slot))\n\t\treturn -1;\n")
replace(786,804,r'''// Require a provisioned Virtual A/B record. Neither querying the HAL
// nor a malformed record authorizes provisioning a new one.
static bool has_snapshot_record()
{
	misc_virtual_ab_message message{};
	std::string err;
	if (!ReadMiscVirtualAbMessage(&message, &err)) {
		ALOGE("Cannot read Virtual A/B record: %s", err.c_str());
		return false;
	}
	return message.version == MISC_VIRTUAL_AB_MESSAGE_VERSION &&
	       message.magic == MISC_VIRTUAL_AB_MAGIC_HEADER;
}

bool set_snapshot_merge_status(MergeStatus status)
{
	const unsigned slot = get_current_slot();
	return slot < kMaxNumSlots && has_snapshot_record() &&
	       SetMiscVirtualAbMergeStatus(slot, status);
}

MergeStatus get_snapshot_merge_status()
{
	const unsigned slot = get_current_slot();
	MergeStatus status;
	if (slot >= kMaxNumSlots || !has_snapshot_record() ||
	    !GetMiscVirtualAbMergeStatus(slot, &status))
		return MergeStatus::UNKNOWN;
	return status;
}

''')
new=''.join(rows)
assert 'mGvmqPlatform' not in new and 'InitMiscVirtualAb' not in new and 'mark_boot_successful(){' in new
msg += emit(q,old,new)
Path("tb371fc-caf.patch").write_bytes(msg.encode())
print(len(msg), len(msg.splitlines()))
