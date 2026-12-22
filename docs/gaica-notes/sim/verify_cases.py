import re,subprocess,sys,json,glob
root=sys.argv[1]
cases=[
("P5 F1/F3/F15 plain questions","test_the_controller_supplies_plain_native_questions_for_mode_and_facets"),
("P5 F1/F3/F15 plain summary","test_status_summary_message_is_plain_language_at_every_step"),
("P5 F2 facets","test_confirm_facets_pre_resolves_not_applicable_rows_the_human_ruled_out"),
("P5 F2 facets","test_confirm_facets_leaves_yes_and_unanswered_facets_to_the_model"),
("P5 F2 facets","test_confirm_facets_never_overwrites_a_row_the_model_already_decided"),
("P5 F2 facets","test_confirm_facets_rejects_bad_input_and_late_use"),
("P5 F4 blank shapes","test_the_plan_draft_shows_the_exact_shapes_the_agent_must_fill"),
("P5 F5 plain message by hook","test_hook_shows_the_plain_message_to_the_person_without_the_model"),
("P5 F6 hook msg discovery","test_hook_message_for_a_project_write_in_discovery_says_where_to_write"),
("P5 F7/F8 fill APPLY/EVAL/DEFER","test_fill_accepts_apply_evaluate_and_defer_lines_with_the_whole_argument"),
("P5 F10 size","test_the_complexity_meter_shows_the_task_size_in_confirm_facets_and_status"),
("P5 F13 pipe denied","test_hook_refuses_to_pipe_controller_output_into_code_and_points_to_query"),
("P4 #1 add-test-check","test_add_test_check_registers_the_shipped_adapter_without_hand_editing_policy"),
("P4 #2 restart carry","test_restart_carries_over_declared_profile_and_intent"),
("P4 #2 restart flags","test_restart_explicit_flags_override_the_previous_task"),
("P4 #2 restart ask","test_hook_asks_the_human_before_restarting_a_sealed_workflow"),
("P4 #3 leftover files","test_leftover_files_block_greenfield_with_a_way_out_naming_them"),
("P4 #4 one-click approve","test_approve_needs_the_human_click_and_then_writes_the_decision"),
("P4 #4 no arm outside prompt","test_hook_will_not_arm_approval_outside_a_prompting_permission_mode"),
("P4 #5 adapter prints","test_shipped_adapter_prints_both_evidence_records_from_the_real_result"),
("P4 #5 hand-run reminder","test_a_test_run_by_hand_while_executing_gets_a_reminder_that_only_verify_counts"),
("P4 #6 inline code denied","test_inline_code_that_reads_or_changes_gaica_files_is_denied_with_the_way_to_ask"),
("P4 #7 immutable","test_identity_change_names_expected_value_and_where_to_find_it"),
("P4 blocked C2 doctor","test_doctor_explains_the_p4_block_in_plain_words_and_offers_a_way_forward"),
("P4 blocks classified","test_every_blocking_reason_is_classified_so_doctor_can_name_the_way_forward"),
("P4 no dead end","test_doctor_offers_a_way_forward_for_every_block_in_every_phase_and_never_a_dead_end"),
("P4 commit recorded","test_manifest_records_the_source_commit_when_known_and_says_unknown_otherwise"),
("P4 commit shown","test_status_summary_shows_the_installed_version_and_commit"),
("P4 discovery N/A by size","test_a_light_greenfield_task_has_pattern_and_template_rows_resolved_by_size"),
("P3 anchor malformed rows","test_anchor_rule_is_total_over_malformed_rows"),
("New order by deps","test_the_controller_orders_steps_by_dependencies_and_rejects_circles"),
("New plan card","test_seal_reorders_steps_and_returns_a_plain_plan_card"),
("New blocks expected+exit","test_every_block_says_what_was_expected_and_the_exact_command_to_get_out"),
("New fill per-line expected","test_fill_rejection_names_the_expected_value_for_each_bad_line"),
("New derived fields","test_the_controller_fills_only_blank_derivable_plan_fields_and_lists_them"),
]
files=glob.glob(root+"/tests/test_*.py")
out=[]
for case,t in cases:
    loc=None
    for f in files:
        txt=open(f).read()
        m=re.search(r"^class (\w+)\(.*?\n(?:(?!^class ).*\n)*?\s+def "+t+r"\(",txt,re.M)
        if m: loc=(f.split("/")[-1][:-3],m.group(1));break
    if not loc: out.append((case,t,"MISSING"));continue
    r=subprocess.run([sys.executable,"-m","unittest",f"{loc[0]}.{loc[1]}.{t}"],cwd=root+"/tests",capture_output=True,text=True)
    out.append((case,t,"PASS" if r.returncode==0 else "FAIL:"+r.stderr[-200:].replace("\n"," ")))
for o in out: print(" | ".join(o))
print(sum(1 for o in out if o[2]=="PASS"),"/",len(out))
