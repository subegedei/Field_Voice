# 실행 검증 결과

검증일: 2026-12-09 (Asia/Seoul).
환경: Python 3.11.15 / Windows-10-10.0.26300-SP0.

**전체 160개: 통과 160, 실패 0, Skip 0.**

물리 하드웨어 시험 4개는 -m 'not hardware'로 제외했습니다. 위 통과 수에 포함하지 않습니다.
이 자동 시험의 Provider 계약은 가짜 클라이언트입니다. 별도 실제 Provider 실행 결과는 FINAL_REPORT.md를 참조합니다.
PyAV MP3→WAV 변환은 로컬에서 실제 인코딩/디코딩한 파일로 검증했습니다.

## 재현 명령

```powershell
.\.venv\Scripts\python.exe -m pytest -q -m "not hardware" --basetemp=outputs/report-tests-temp --junitxml="outputs\autonomous-verification\tests.xml"
.\.venv\Scripts\ruff.exe check src tests scripts
.\.venv\Scripts\ruff.exe format --check src tests scripts
.\.venv\Scripts\python.exe scripts/gui_smoke.py
uv --cache-dir .uv-cache build --offline
```

Windows asyncio 내부 소켓을 허용한 실행 환경에서 테스트했습니다.
Ruff/포맷 검사와 sdist/wheel 빌드 통과. GUI는 오프스크린 렌더링·정상/부분 실패·종료 검증.

## 설치된 주요 버전

| 패키지 | 버전 |
|---|---|
| PySide6 | 6.12.1 |
| qasync | 0.28.0 |
| numpy | 2.4.6 |
| soundfile | 0.14.0 |
| sounddevice | 0.5.6 |
| pytest | 9.2.0 |
| ruff | 0.17.6 |
| faster-whisper | 1.2.1 |
| openai | 2.54.0 |
| edge-tts | 7.4.2 |
| av | 16.1.0 |

## 테스트별 결과

| 테스트 | 결과 | 초 |
|---|---|---:|
| tests.integration.test_glossary_reference.test_reference_reaches_translation_without_source_rewriting | PASS | 0.021 |
| tests.integration.test_gui_controls.test_settings_save_keeps_event_loop_responsive | PASS | 0.012 |
| tests.integration.test_gui_controls.test_gui_work_is_bounded_and_new_work_rejected_while_closing | PASS | 0.001 |
| tests.integration.test_lifecycle.test_same_language_slow_device_has_independent_delivery | PASS | 0.328 |
| tests.integration.test_lifecycle.test_inflight_limit_bounds_reorder_buffers | PASS | 0.486 |
| tests.integration.test_lifecycle.test_failure_while_stopping_device_does_not_kill_worker | PASS | 0.019 |
| tests.integration.test_lifecycle.test_retain_content_is_explicit | PASS | 0.018 |
| tests.integration.test_lifecycle.test_real_profile_audio_cleanup_without_calling_real_providers | PASS | 0.015 |
| tests.integration.test_lifecycle.test_gui_lifecycle_offscreen | PASS | 0.766 |
| tests.integration.test_lifecycle.test_cancel_before_processing_and_invalid_targets | PASS | 0.010 |
| tests.integration.test_pipeline.test_001_basic_three_language_pipeline | PASS | 0.016 |
| tests.integration.test_pipeline.test_002_ten_consecutive_in_order | PASS | 0.044 |
| tests.integration.test_pipeline.test_003_inverted_processing_completion | PASS | 0.145 |
| tests.integration.test_pipeline.test_004_concurrent_managers | PASS | 0.109 |
| tests.integration.test_pipeline.test_005_language_tasks_are_parallel | PASS | 0.058 |
| tests.integration.test_pipeline.test_006_same_device_no_overlap | PASS | 0.458 |
| tests.integration.test_pipeline.test_007_different_devices_overlap | PASS | 0.105 |
| tests.integration.test_pipeline.test_008_language_failure_does_not_block_next | PASS | 0.022 |
| tests.integration.test_pipeline.test_009_tts_timeout_and_retry_limit | PASS | 0.352 |
| tests.integration.test_pipeline.test_010_disconnect_mid_playback | PASS | 0.126 |
| tests.integration.test_pipeline.test_011_reconnect_no_stale_replay | PASS | 0.025 |
| tests.integration.test_pipeline.test_012_queue_saturation_rejects_explicitly | PASS | 0.024 |
| tests.integration.test_pipeline.test_013_ten_devices_one_language_shared_tts | PASS | 0.026 |
| tests.integration.test_pipeline.test_014_priority_bypasses_unready_normal | PASS | 0.135 |
| tests.integration.test_pipeline.test_015_shutdown_cancels_work_and_workers | PASS | 0.014 |
| tests.integration.test_pipeline.test_016_target_membership_skips_non_target_sequence | PASS | 0.018 |
| tests.integration.test_pipeline.test_017_offline_no_api_or_model | PASS | 0.020 |
| tests.integration.test_pipeline.test_018_device_files_match_language_tones | PASS | 0.026 |
| tests.integration.test_pipeline.test_file_input_and_normalized_copy_cleanup | PASS | 0.064 |
| tests.integration.test_pipeline.test_expiry_releases_following_sequence | PASS | 0.073 |
| tests.integration.test_pipeline.test_cancel_releases_following_sequence | PASS | 0.019 |
| tests.integration.test_pipeline.test_slow_device_does_not_stall_other_devices | PASS | 0.265 |
| tests.integration.test_pipeline.test_transient_retry_and_permanent_no_retry | PASS | 0.020 |
| tests.integration.test_pipeline.test_hung_output_times_out | PASS | 0.057 |
| tests.integration.test_pipeline.test_input_queue_wait_expiry | PASS | 0.112 |
| tests.integration.test_pipeline.test_logs_do_not_store_instruction_content | PASS | 0.025 |
| tests.integration.test_preprocessing_pipeline.test_full_mock_remains_fixture_based_with_noise_option | PASS | 0.074 |
| tests.integration.test_preprocessing_pipeline.test_filtered_wav_reaches_stt_and_failure_releases_next_sequence | PASS | 0.056 |
| tests.performance.test_load.test_load_no_loss_order_overlap_or_leaks[A-10-3-1] | PASS | 0.093 |
| tests.performance.test_load.test_load_no_loss_order_overlap_or_leaks[B-100-3-1] | PASS | 0.482 |
| tests.performance.test_load.test_load_no_loss_order_overlap_or_leaks[C-100-30-1] | PASS | 1.729 |
| tests.performance.test_load.test_load_no_loss_order_overlap_or_leaks[D-100-30-3] | PASS | 1.909 |
| tests.performance.test_load.test_repeated_benchmark_uses_fresh_sessions | PASS | 0.128 |
| tests.unit.test_asr_evaluation.test_known_levenshtein[-abc-3] | PASS | 0.000 |
| tests.unit.test_asr_evaluation.test_known_levenshtein[abc--3] | PASS | 0.000 |
| tests.unit.test_asr_evaluation.test_known_levenshtein[abc-abc-0] | PASS | 0.000 |
| tests.unit.test_asr_evaluation.test_known_levenshtein[kitten-sitting-3] | PASS | 0.000 |
| tests.unit.test_asr_evaluation.test_known_levenshtein[reference4-prediction4-1] | PASS | 0.000 |
| tests.unit.test_asr_evaluation.test_scores_micro_average_and_never_exposes_text | PASS | 0.004 |
| tests.unit.test_asr_evaluation.test_nfc_whitespace_empty_prediction_and_unbounded_error_rate | PASS | 0.003 |
| tests.unit.test_asr_evaluation.test_incomplete_or_misleading_inputs_rejected[duplicate] | PASS | 0.002 |
| tests.unit.test_asr_evaluation.test_incomplete_or_misleading_inputs_rejected[missing] | PASS | 0.002 |
| tests.unit.test_asr_evaluation.test_incomplete_or_misleading_inputs_rejected[empty] | PASS | 0.006 |
| tests.unit.test_asr_evaluation.test_incomplete_or_misleading_inputs_rejected[substring] | PASS | 0.002 |
| tests.unit.test_asr_evaluation.test_incomplete_or_misleading_inputs_rejected[origin] | PASS | 0.002 |
| tests.unit.test_asr_evaluation.test_work_and_file_size_budgets | PASS | 0.007 |
| tests.unit.test_asr_evaluation.test_cli_refuses_input_overwrite_and_existing_report | PASS | 0.008 |
| tests.unit.test_asr_evaluation.test_locked_manifest_detects_omissions_and_changed_gold[none] | PASS | 0.007 |
| tests.unit.test_asr_evaluation.test_locked_manifest_detects_omissions_and_changed_gold[missing] | PASS | 0.004 |
| tests.unit.test_asr_evaluation.test_locked_manifest_detects_omissions_and_changed_gold[extra] | PASS | 0.003 |
| tests.unit.test_asr_evaluation.test_locked_manifest_detects_omissions_and_changed_gold[reference] | PASS | 0.003 |
| tests.unit.test_asr_evaluation.test_locked_manifest_detects_omissions_and_changed_gold[terms] | PASS | 0.003 |
| tests.unit.test_asr_evaluation.test_locked_manifest_detects_omissions_and_changed_gold[origin] | PASS | 0.003 |
| tests.unit.test_asr_evaluation.test_locked_manifest_detects_omissions_and_changed_gold[hash] | PASS | 0.003 |
| tests.unit.test_asr_evaluation.test_manifest_and_pin_must_be_supplied_together | PASS | 0.002 |
| tests.unit.test_audio_adapters.test_real_output_uses_independent_stream_instances | PASS | 0.008 |
| tests.unit.test_audio_adapters.test_virtual_faults_are_observable[start] | PASS | 0.004 |
| tests.unit.test_audio_adapters.test_virtual_faults_are_observable[during] | PASS | 0.017 |
| tests.unit.test_audio_adapters.test_virtual_faults_are_observable[hang] | PASS | 0.123 |
| tests.unit.test_audio_adapters.test_virtual_missing_file_and_reconnect | PASS | 0.003 |
| tests.unit.test_audio_adapters.test_recorder_resamples_bounds_and_detects_silence | PASS | 0.007 |
| tests.unit.test_audio_adapters.test_recorder_cancel_creates_no_file | PASS | 0.002 |
| tests.unit.test_audio_adapters.test_cancel_during_native_recorder_open_closes_late_stream | PASS | 0.002 |
| tests.unit.test_cli_options.test_conflicting_options_fail_before_creating_session[options0] | PASS | 0.003 |
| tests.unit.test_cli_options.test_conflicting_options_fail_before_creating_session[options1] | PASS | 0.002 |
| tests.unit.test_cli_options.test_conflicting_options_fail_before_creating_session[options2] | PASS | 0.002 |
| tests.unit.test_cli_options.test_conflicting_options_fail_before_creating_session[options3] | PASS | 0.002 |
| tests.unit.test_cli_options.test_conflicting_options_fail_before_creating_session[options4] | PASS | 0.002 |
| tests.unit.test_cli_options.test_conflicting_options_fail_before_creating_session[options5] | PASS | 0.002 |
| tests.unit.test_cli_options.test_conflicting_options_fail_before_creating_session[options6] | PASS | 0.002 |
| tests.unit.test_core.test_reorder_waits_for_expected_sequence | PASS | 0.001 |
| tests.unit.test_core.test_reorder_rejects_unknown_and_duplicate | PASS | 0.001 |
| tests.unit.test_core.test_reorder_priority_exception | PASS | 0.001 |
| tests.unit.test_core.test_invalid_settings[patch0] | PASS | 0.004 |
| tests.unit.test_core.test_invalid_settings[patch1] | PASS | 0.003 |
| tests.unit.test_core.test_invalid_settings[patch2] | PASS | 0.003 |
| tests.unit.test_core.test_invalid_settings[patch3] | PASS | 0.003 |
| tests.unit.test_core.test_invalid_settings[patch4] | PASS | 0.003 |
| tests.unit.test_core.test_invalid_settings[patch5] | PASS | 0.003 |
| tests.unit.test_core.test_duplicate_device_mapping | PASS | 0.003 |
| tests.unit.test_core.test_terminology_preserves_quantity_negation_and_raw | PASS | 0.004 |
| tests.unit.test_core.test_invalid_wav[] | PASS | 0.001 |
| tests.unit.test_core.test_invalid_wav[not-a-wave] | PASS | 0.004 |
| tests.unit.test_core.test_invalid_wav[RIFF\x00\x00\x00\x00WAVE] | PASS | 0.006 |
| tests.unit.test_core.test_wav_normalization_and_limits | PASS | 0.016 |
| tests.unit.test_core.test_mock_tts_wav_and_frequency[vi-440] | PASS | 0.006 |
| tests.unit.test_core.test_mock_tts_wav_and_frequency[th-660] | PASS | 0.006 |
| tests.unit.test_core.test_mock_tts_wav_and_frequency[ne-880] | PASS | 0.005 |
| tests.unit.test_core.test_mock_stt_requires_explicit_matching_fixture | PASS | 0.106 |
| tests.unit.test_core.test_terminal_state_cannot_be_reopened | PASS | 0.000 |
| tests.unit.test_core.test_sequence_capacity_and_queue_accounting | PASS | 0.017 |
| tests.unit.test_core.test_yaml_overlay | PASS | 0.005 |
| tests.unit.test_core.test_explicit_profile_mode_wins_over_default_env_mode | PASS | 0.013 |
| tests.unit.test_event_log.test_slow_event_disk_does_not_block_event_loop | PASS | 0.013 |
| tests.unit.test_event_log.test_log_write_failure_is_explicit_and_worker_joins | PASS | 0.004 |
| tests.unit.test_glossary_data.test_reproducible_export_and_no_legal_training_target | PASS | 0.024 |
| tests.unit.test_glossary_data.test_duplicate_id_and_count_mismatch_rejected | PASS | 0.004 |
| tests.unit.test_glossary_data.test_reference_preserves_original_numbers_and_negation[\uacf5\uad6c\ub9ac\ub97c 3\uac1c \uc62e\uae30\uc9c0 \ub9c8\uc138\uc694.] | PASS | 0.002 |
| tests.unit.test_glossary_data.test_reference_preserves_original_numbers_and_negation[6\ub8e8\ubca0\uc640 3\ud5e4\ubca0\ub97c \ud655\uc778\ud558\uc138\uc694.] | PASS | 0.002 |
| tests.unit.test_glossary_data.test_ambiguous_aliases_and_substrings_not_injected[TBM \uac00\ub3d9] | PASS | 0.002 |
| tests.unit.test_glossary_data.test_ambiguous_aliases_and_substrings_not_injected[\ud55c \uac1c\ub97c \uc62e\uae30\uc138\uc694] | PASS | 0.002 |
| tests.unit.test_glossary_data.test_ambiguous_aliases_and_substrings_not_injected[\ud638\uc774\uc2a4\ud2b8 \uc815\uc9c0] | PASS | 0.002 |
| tests.unit.test_glossary_data.test_ambiguous_aliases_and_substrings_not_injected[\uacf5\uad6c\ub9ac\ud68c\uc0ac] | PASS | 0.002 |
| tests.unit.test_glossary_data.test_ambiguous_aliases_and_substrings_not_injected[\uae30\uc2a4\ud1a4] | PASS | 0.002 |
| tests.unit.test_glossary_data.test_asr_template_reports_missing_audio_not_ready | PASS | 0.008 |
| tests.unit.test_glossary_data.test_asr_validation_detects_split_leakage_duplicate_and_escape | PASS | 0.020 |
| tests.unit.test_model_setup.test_nested_processor_export_preserves_source_features | PASS | 0.006 |
| tests.unit.test_model_setup.test_processor_validation_rejects_incompatible_dimensions[overrides0] | PASS | 0.002 |
| tests.unit.test_model_setup.test_processor_validation_rejects_incompatible_dimensions[overrides1] | PASS | 0.003 |
| tests.unit.test_model_setup.test_processor_validation_rejects_incompatible_dimensions[overrides2] | PASS | 0.002 |
| tests.unit.test_model_setup.test_conversion_hash_revision_and_no_overwrite | PASS | 0.037 |
| tests.unit.test_model_setup.test_missing_local_model_never_downloads_or_loads_base | PASS | 0.004 |
| tests.unit.test_model_setup.test_doctor_reports_missing_local_runtime | PASS | 0.007 |
| tests.unit.test_noise_reduction.test_overlap_add_preserves_boundaries_when_gain_is_one[1] | PASS | 0.033 |
| tests.unit.test_noise_reduction.test_overlap_add_preserves_boundaries_when_gain_is_one[17] | PASS | 0.001 |
| tests.unit.test_noise_reduction.test_overlap_add_preserves_boundaries_when_gain_is_one[511] | PASS | 0.001 |
| tests.unit.test_noise_reduction.test_overlap_add_preserves_boundaries_when_gain_is_one[512] | PASS | 0.001 |
| tests.unit.test_noise_reduction.test_overlap_add_preserves_boundaries_when_gain_is_one[513] | PASS | 0.001 |
| tests.unit.test_noise_reduction.test_overlap_add_preserves_boundaries_when_gain_is_one[16000] | PASS | 0.002 |
| tests.unit.test_noise_reduction.test_disabled_preprocessing_preserves_samples_and_silence_stays_finite | PASS | 0.001 |
| tests.unit.test_noise_reduction.test_stationary_synthetic_noise_is_reduced_without_changing_length | PASS | 0.003 |
| tests.unit.test_noise_reduction.test_wav_comparison_preserves_source_and_has_no_remote_or_playback | PASS | 0.022 |
| tests.unit.test_provider_contracts.test_openai_uses_structured_data_and_preserves_untrusted_text | PASS | 0.004 |
| tests.unit.test_provider_contracts.test_openai_invalid_response_is_permanent[not json] | PASS | 0.002 |
| tests.unit.test_provider_contracts.test_openai_invalid_response_is_permanent[{"language":"th","translated_text":"abc"}] | PASS | 0.001 |
| tests.unit.test_provider_contracts.test_openai_invalid_response_is_permanent[{"language":"vi","translated_text":""}] | PASS | 0.001 |
| tests.unit.test_provider_contracts.test_openai_invalid_response_is_permanent[{"language":"ko","translated_text":"\ud55c\uad6d\uc5b4"}] | PASS | 0.001 |
| tests.unit.test_provider_contracts.test_openai_transient_http_failure_hides_exception_body | PASS | 0.001 |
| tests.unit.test_provider_contracts.test_real_mode_requires_explicit_credentials | PASS | 0.000 |
| tests.unit.test_provider_contracts.test_whisper_cached_model_and_native_lock | PASS | 0.064 |
| tests.unit.test_provider_contracts.test_whisper_cpu_fallback_requires_explicit_policy | PASS | 0.004 |
| tests.unit.test_provider_contracts.test_whisper_passes_terminology_as_hint_without_rewriting_output | PASS | 0.002 |
| tests.unit.test_provider_contracts.test_edge_voice_validation_and_cleanup | PASS | 0.006 |
| tests.unit.test_provider_contracts.test_actual_mp3_decoder_produces_pcm16_wav | PASS | 0.068 |
| tests.unit.test_recording_pack.test_reading_prompts_are_not_transcripts_and_existing_pack_is_preserved | PASS | 0.007 |
| tests.unit.test_tts_demo.test_prepared_fixture_origin_is_explicit | PASS | 0.000 |
| tests.unit.test_tts_demo.test_unknown_korean_is_never_silently_mock_translated | PASS | 0.000 |
| tests.unit.test_tts_demo.test_prepared_text_rejects_invalid_content[ -translations0] | PASS | 0.000 |
| tests.unit.test_tts_demo.test_prepared_text_rejects_invalid_content[source-translations1] | PASS | 0.000 |
| tests.unit.test_tts_demo.test_prepared_text_rejects_invalid_content[source-translations2] | PASS | 0.000 |
| tests.unit.test_tts_demo.test_prepared_text_rejects_invalid_content[source-translations3] | PASS | 0.000 |
| tests.unit.test_tts_demo.test_user_supplied_translations_match_source | PASS | 0.003 |
| tests.unit.test_tts_demo.test_tts_export_records_provenance_format_and_hash | PASS | 0.019 |
| tests.unit.test_tts_demo.test_tts_export_isolates_language_failure | PASS | 0.013 |
| tests.unit.test_tts_demo.test_repeated_tts_export_has_unique_sessions | PASS | 0.019 |
| tests.unit.test_tts_demo.test_unconfigured_language_rejected_before_any_service_call | PASS | 0.007 |
| tests.unit.test_tts_demo.test_doctor_reports_missing_configuration_without_secrets | PASS | 0.004 |
| tests.unit.test_tts_demo.test_doctor_missing_package_is_actionable | PASS | 0.005 |
| tests.unit.test_verification_runner.test_runner_records_failure_and_continues_without_launching_tools[exit] | PASS | 0.015 |
| tests.unit.test_verification_runner.test_runner_records_failure_and_continues_without_launching_tools[timeout] | PASS | 0.014 |

## 원본 증거

[JUnit XML](validation/test-results.xml)
SHA256: `0dfae5785dd26b4dc501f1ee3633d2135fc2edd6dbeb07b72d1c0c7d08046d81`

테스트 수는 파라미터화된 케이스를 각각 계산합니다. 예제 Mock WAV를 실제 한국어 인식 평가에 쓰지 않았습니다.
