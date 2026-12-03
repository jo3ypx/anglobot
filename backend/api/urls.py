"""
api/urls.py

Rotas da API, incluídas a partir de config/urls.py com o prefixo /api/.

Cada rota liga um caminho a uma view de api/views/; a validação do pedido é dos
serializers e as regras de negócio dos services.
"""
from django.urls import path

from .views.system.activity_lock import (
    claim_activity_lock_view,
    heartbeat_activity_lock_view,
    release_activity_lock_view,
)
from .views.system.feature_flags import feature_flags_view
from .views.chat.chat import (
    ChatView,
    chat_block_status,
    free_talk_suggested_replies,
    free_talk_topics,
    transcribe_chat_audio,
)
from .views.placement.placement import (start_placement_view, submit_placement_answer_view,
                                        abandon_placement_view, time_up_placement_view)
from .views.curriculum.roadmap import get_roadmap, get_unit_detail, get_lesson_step_content
from .views.user.progress import (
    get_user_progress, init_user_progress, mark_resource_seen, post_study_ping, profile_metrics, update_user_progress,
)
from .views.lesson.script import post_lesson_script_turn
from .views.lesson.step_content import get_step_content
from .views.practice.reference_sheets import get_reference_sheets
from .views.practice.saved_sections import saved_section_delete, saved_sections
from .views.exam.assessment import (
    start_exam, score_module, submit_module_score,
    submit_writing, submit_speaking, complete_exam, abandon_exam,
    exam_availability, exam_history, exam_module_info, exam_state, save_answers,
    progress_check_history,
    transcribe_speaking_answer,
    speaking_dialogue_turn,
    exam_speaking_transition,
    exam_speaking_long_turn,
)
from .views.progress_check.progress_check import (
    start_progress_check, abandon_progress_check, progress_check_availability,
    score_progress_check_module, complete_progress_check, progress_check_module_info,
    transcribe_progress_check_speaking_answer, save_progress_check_answers,
)
from .views.user.vocabulary import (
    add_vocabulary_word, get_vocabulary_bank, get_dynamic_vocabulary_word, remove_vocabulary_word,
)
from .views.practice.topics import (
    get_practice_grammar_next, get_practice_listening_next, get_practice_reading_next,
)
from .views.practice.practice_bank import (
    check_practice_bank_answer,
    get_practice_bank_list,
    get_practice_bank_next,
    get_practice_suggestions,
    get_practice_writing_feedback,
    post_practice_bank_lesson_turn,
    post_practice_spoken_finish,
    post_practice_spoken_turn,
)
from .views.user.audio_recordings import (
    analyse_recording,
    save_recording, get_recordings, delete_recording, play_recording,
)
from .views.tts.tts import synthesize_speech
from .views.translation.translation import translate_text
from .views.user.interests import get_interests
from .views.account.support import report_bug

from .views.account.auth import (
    register_view,
    email_verify_view,
    email_verify_resend_view,
    password_reset_request_view,
    password_reset_confirm_view,
    change_password_view,
    delete_account_view,
    export_data_view,
    cookie_token_refresh_view,
    logout_view,
)
from .views.account.profile import me_view, check_username_view, set_username_view
from .views.account.two_factor import (
    two_factor_setup_view,
    two_factor_enable_view,
    two_factor_disable_view,
    two_factor_login_verify_view,
    two_factor_regenerate_backup_codes_view,
    logout_all_devices_view,
)

urlpatterns = [
    # ── Auth ──────────────────────────────────────────────────────────────────
    path("auth/register/", register_view, name="auth-register"),
    path("auth/email-verify/resend/", email_verify_resend_view, name="auth-email-verify-resend"),
    path("auth/email-verify/<str:token>/", email_verify_view, name="auth-email-verify"),
    path("auth/password-reset/", password_reset_request_view, name="auth-password-reset"),
    path("auth/password-reset/confirm/", password_reset_confirm_view, name="auth-password-reset-confirm"),
    path("auth/change-password/", change_password_view, name="auth-change-password"),
    path("auth/delete-account/", delete_account_view, name="auth-delete-account"),
    path("auth/export-data/", export_data_view, name="auth-export-data"),
    path("auth/me/", me_view, name="auth-me"),
    path("auth/check-username/", check_username_view, name="auth-check-username"),
    path("auth/set-username/", set_username_view, name="auth-set-username"),
    path("auth/refresh/", cookie_token_refresh_view, name="auth-refresh"),
    path("auth/logout/", logout_view, name="auth-logout"),

    # ── Auth — 2FA / terminar sessões ──────────
    path("auth/2fa/setup/", two_factor_setup_view, name="auth-2fa-setup"),
    path("auth/2fa/enable/", two_factor_enable_view, name="auth-2fa-enable"),
    path("auth/2fa/disable/", two_factor_disable_view, name="auth-2fa-disable"),
    path("auth/2fa/login-verify/", two_factor_login_verify_view, name="auth-2fa-login-verify"),
    path(
        "auth/2fa/regenerate-backup-codes/",
        two_factor_regenerate_backup_codes_view,
        name="auth-2fa-regenerate-backup-codes",
    ),
    path("auth/logout-all-devices/", logout_all_devices_view, name="auth-logout-all-devices"),

    # ── Chat ──────────────────────────────────────────────────────────────────
    path("chat/", ChatView.as_view(), name="chat"),
    path("chat/transcribe/", transcribe_chat_audio, name="chat-transcribe"),
    path("chat/free-talk/suggested-replies/", free_talk_suggested_replies, name="free-talk-suggestions"),
    path("chat/free-talk/topics/", free_talk_topics, name="free-talk-topics"),
    path("chat/block-status/", chat_block_status, name="chat-block-status"),

    # ── Interests ─────────────────────────────────────────────────────────────
    path("interests/", get_interests, name="interests"),

    # ── Placement ─────────────────────────────────────────────────────────────
    path("placement/start/", start_placement_view, name="placement-start"),
    path("placement/answer/", submit_placement_answer_view, name="placement-answer"),
    # O tempo acabou: fecha a sessão e grava o PlacementAttempt.
    path("placement/time-up/", time_up_placement_view, name="placement-time-up"),
    # Abandono próprio do teste de nivelamento: a sessão vive em cache e não em
    # ExamSession, por isso o endpoint de abandono do exame não a reconhece.
    path("placement/abandon/", abandon_placement_view, name="placement-abandon"),

    # ── Roadmap ───────────────────────────────────────────────────────────────
    path("roadmap/", get_roadmap, name="roadmap"),
    path("roadmap/unit/<str:unit_id>/", get_unit_detail, name="unit-detail"),
    # Conteúdo de um step de uma unidade, à parte do detalhe da unidade acima.
    path("roadmap/unit/<str:unit_id>/step/<str:step>/", get_lesson_step_content, name="lesson-step-content"),

    # ── Progress ──────────────────────────────────────────────────────────────
    path("progress/", get_user_progress, name="user-progress"),
    path("progress/init/", init_user_progress, name="init-progress"),
    path("progress/update/", update_user_progress, name="update-progress"),
    path("progress/resource-seen/", mark_resource_seen, name="mark-resource-seen"),
    path("progress/study-ping/", post_study_ping, name="study-ping"),
    path("profile/metrics/", profile_metrics, name="profile-metrics"),

    # ── Lesson content ────────────────────────────────────────────────────────
    # Um turno de um step com guião: o código conduz a lição e o modelo só
    # produz fala (services/lesson/script/).
    path("lesson/script/", post_lesson_script_turn, name="lesson-script-turn"),
    # Conteúdo de um step concluído, para o modal do step no roadmap.
    path("lesson/step-content/", get_step_content, name="lesson-step-content"),

    # ── Assessment — Progress Check ───────────────────────────────────────────
    # Os endpoints do Progress Check acompanham os do exame de nível, sobre
    # ProgressCheckSession, ProgressCheckExercise e ProgressCheckExam.
    path("progress-check/start/", start_progress_check, name="progress-check-start"),
    path("progress-check/module-info/", progress_check_module_info, name="progress-check-module-info"),
    path("progress-check/abandon/", abandon_progress_check, name="progress-check-abandon"),
    path("progress-check/availability/", progress_check_availability, name="progress-check-availability"),
    # Equivalente a "exam/answers/": grava as respostas parciais e a posição
    # actual na sessão.
    path("progress-check/answers/", save_progress_check_answers, name="progress-check-answers"),
    # Transcrição própria do Progress Check: sem esta rota, o frontend usaria a
    # do exame e o áudio do Progress Check não ficaria guardado na sessão certa.
    path(
        "progress-check/speaking/transcribe/",
        transcribe_progress_check_speaking_answer,
        name="progress-check-speaking-transcribe",
    ),
    # Correcção de um módulo no servidor e fecho da sessão com a nota final
    # ponderada.
    path("progress-check/score-module/", score_progress_check_module, name="progress-check-score-module"),
    path("progress-check/complete/", complete_progress_check, name="progress-check-complete"),
    path("progress-check/history/", progress_check_history, name="progress-check-history"),

    # ── Assessment — Level Exam ───────────────────────────────────────────────
    path("exam/start/", start_exam, name="exam-start"),
    path("exam/score-module/", score_module, name="exam-score-module"),
    path("exam/module/", submit_module_score, name="exam-module"),
    path("exam/writing/", submit_writing, name="exam-writing"),
    path("exam/speaking/", submit_speaking, name="exam-speaking"),
    path("exam/speaking/transcribe/", transcribe_speaking_answer, name="exam-speaking-transcribe"),
    path("exam/speaking/dialogue/", speaking_dialogue_turn, name="exam-speaking-dialogue"),
    path("exam/speaking/transition/", exam_speaking_transition, name="exam-speaking-transition"),
    path("exam/speaking/long-turn/", exam_speaking_long_turn, name="exam-speaking-long-turn"),
    path("exam/complete/", complete_exam, name="exam-complete"),
    path("exam/abandon/", abandon_exam, name="exam-abandon"),
    path("exam/availability/", exam_availability, name="exam-availability"),
    path("exam/module-info/", exam_module_info, name="exam-module-info"),
    path("exam/state/", exam_state, name="exam-state"),
    path("exam/history/", exam_history, name="exam-history"),
    path("exam/answers/", save_answers, name="exam-answers"),

    # ── Vocabulary ────────────────────────────────────────────────────────────
    path("dictionary/random-word/", get_dynamic_vocabulary_word, name="random-word"),
    path("feature-flags/", feature_flags_view, name="feature-flags"),

    # ── Ferrolho de actividade ────────────────────────────────────────────────
    # Uma conta, uma actividade de cada vez (services/system/activity_lock.py).
    path("activity/claim/", claim_activity_lock_view, name="activity-claim"),
    path("activity/heartbeat/", heartbeat_activity_lock_view, name="activity-heartbeat"),
    path("activity/release/", release_activity_lock_view, name="activity-release"),
    path("vocabulary/add/", add_vocabulary_word, name="vocabulary-add"),
    path("vocabulary/bank/", get_vocabulary_bank, name="vocabulary-bank"),
    path("vocabulary/<int:entry_id>/", remove_vocabulary_word, name="vocabulary-remove"),

    # ── Practice ──────────────────────────────────────────────────────────────
    # grammar/listening/reading "next": o tema da conversa livre do cartão
    # "Suggested for you" quando não há sugestões (selectors/practice/topics.py).
    path("practice/grammar/next/", get_practice_grammar_next, name="practice-grammar-next"),
    path("practice/bank/next/", get_practice_bank_next, name="practice-bank-next"),
    path("practice/bank/list/", get_practice_bank_list, name="practice-bank-list"),
    path("practice/reference-sheets/", get_reference_sheets, name="practice-reference-sheets"),
    path("practice/saved-sections/", saved_sections, name="practice-saved-sections"),
    path("practice/saved-sections/<int:saved_id>/", saved_section_delete, name="practice-saved-section-delete"),
    path("practice/bank/answer/", check_practice_bank_answer, name="practice-bank-answer"),
    path("practice/bank/lesson-turn/", post_practice_bank_lesson_turn, name="practice-bank-lesson-turn"),
    path("practice/suggestions/", get_practice_suggestions, name="practice-suggestions"),
    path("practice/writing/feedback/", get_practice_writing_feedback, name="practice-writing-feedback"),
    path("practice/speaking/turn/", post_practice_spoken_turn, name="practice-speaking-turn"),
    path("practice/speaking/finish/", post_practice_spoken_finish, name="practice-speaking-finish"),
    path("practice/reading/next/", get_practice_reading_next, name="practice-reading-next"),
    path("practice/listening/next/", get_practice_listening_next, name="practice-listening-next"),


    # ── Recordings ────────────────────────────────────────────────────────────
    path("recordings/save/", save_recording, name="recording-save"),
    path("recordings/", get_recordings, name="recordings-get"),
    path("recordings/delete/", delete_recording, name="recording-delete"),
    path("recordings/<int:recording_id>/clarity/", analyse_recording, name="recording-clarity"),
    # Ouvir uma gravação do próprio aluno, de qualquer tipo: todas estão
    # encriptadas em repouso e nenhuma é servida pelo URL do storage.
    path(
        "recordings/<int:recording_id>/play/",
        play_recording,
        name="recording-play",
    ),
    # O mesmo endpoint pelo caminho que um frontend guardado em cache pede;
    # aponta para a mesma view.
    path(
        "recordings/reading/<int:recording_id>/play/",
        play_recording,
        name="recording-reading-play",
    ),


    # ── TTS / Translation ─────────────────────────────────────────────────────
    path("tts/", synthesize_speech, name="tts"),
    path("translate/", translate_text, name="translate"),

    # ── Support ────────────────────────────────────────────────────────────────
    path("support/report-bug/", report_bug, name="support-report-bug"),
]
