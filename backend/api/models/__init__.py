"""
api/models/__init__.py

Ponto único de importação dos modelos: re-exporta todos os modelos das
sub-pastas por domínio, para o resto da app poder escrever
`from ..models import X` sem conhecer a pasta onde X vive.
"""

from .account.auth_token import EmailVerificationToken, PasswordResetToken
from .curriculum.curriculum import CurriculumLevel, CurriculumUnit
from .curriculum.word_of_the_day import WordOfTheDayEntry
from .user.user import UserProfile, UserProgress
from .placement.placement import PlacementQuestion, PlacementAttempt
from .user.wordbank import WordBankEntry
from .user.interest import Interest
from .exam.level_exam import Exam, ExamExercise, ExamManager
from .progress_check.progress_check_exam import ProgressCheckExam, ProgressCheckExercise, ProgressCheckExamManager
from .practice.practice_exercise import PracticeExercise
from .practice.practice_completion import PracticeCompletion
from .lesson.lesson_content import LessonStepContent
from .lesson.lesson_session import LessonStepSession
from .lesson.reference_sheet import ReferenceSheet
from .exam.session import ExamSession
from .progress_check.session import ProgressCheckSession
from .chat.moderation import FreeTalkModeration
from .user.learning import VocabularyEntry, AudioRecording, LearningAttempt, SavedSection, StudyDay
from .system.activity_lock import ActivityLock
from .system.feature_flag import FeatureFlag

# Nomes exportados por `from api.models import *` e lista do que este pacote
# disponibiliza, agrupados pelo domínio de origem.
__all__ = [
    # auth
    "EmailVerificationToken",
    "PasswordResetToken",
    # curriculum
    "CurriculumLevel",
    "CurriculumUnit",
    "WordOfTheDayEntry",
    # user
    "UserProfile",
    "UserProgress",
    # placement
    "PlacementQuestion",
    "PlacementAttempt",
    # reference
    "WordBankEntry",
    "Interest",
    # exam
    "Exam",
    "ExamExercise",
    "ExamManager",
    # progress check
    "ProgressCheckExam",
    "ProgressCheckExercise",
    "ProgressCheckExamManager",
    # practice bank
    "PracticeExercise",
    "PracticeCompletion",
    # lessons
    "LessonStepContent",
    "LessonStepSession",
    "ReferenceSheet",
    # sessions
    "ExamSession",
    "ProgressCheckSession",
    # conversation
    "FreeTalkModeration",
    # learning
    "VocabularyEntry",
    "AudioRecording",
    "LearningAttempt",
    "SavedSection",
    "StudyDay",
    # system / feature flags
    "ActivityLock",
    "FeatureFlag",
]
