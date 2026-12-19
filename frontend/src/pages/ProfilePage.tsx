import {
  AlertTriangle,
  Clock,
  Edit3,
  ExternalLink,
  GraduationCap,
  Heart,
  Loader2,
  Sparkles,
  Target,
  Trash2,
  Wrench,
} from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import {
  ApiError,
  fetchMyRecommendations,
  type RatedSkill,
  type RecommendationItem,
} from "../services/api";

function normalizeDisplaySkills(rawSkills: Array<RatedSkill | string>): RatedSkill[] {
  return rawSkills.map((item) =>
    typeof item === "string"
      ? { slug: null, name: item, level: 3 }
      : { slug: item.slug ?? null, name: item.name, level: item.level ?? 3 },
  );
}

export function ProfilePage() {
  const { user, profile, token, removeAccount } = useAuth();
  const navigate = useNavigate();

  const [recs, setRecs] = useState<RecommendationItem[]>([]);
  const [recsLoading, setRecsLoading] = useState(false);
  const [showDeleteModal, setShowDeleteModal] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [deleteError, setDeleteError] = useState<string | null>(null);

  const ratedSkills = normalizeDisplaySkills(profile?.skills || []);
  const hasProfileData = Boolean(
    profile?.education_level || profile?.branch || ratedSkills.length > 0,
  );

  useEffect(() => {
    if (!token || !hasProfileData) {
      setRecs([]);
      return;
    }
    const controller = new AbortController();
    setRecsLoading(true);
    fetchMyRecommendations(token, 3, controller.signal)
      .then((res) => setRecs(res.recommendations))
      .catch(() => {
        if (!controller.signal.aborted) {
          setRecs([]);
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setRecsLoading(false);
        }
      });
    return () => controller.abort();
  }, [token, hasProfileData, profile?.updated_at]);

  const handleConfirmDelete = async () => {
    setDeleting(true);
    setDeleteError(null);
    try {
      await removeAccount();
      navigate("/", { replace: true });
    } catch (err) {
      setDeleteError(
        err instanceof ApiError
          ? err.message
          : "Unable to delete your account right now.",
      );
      setDeleting(false);
    }
  };

  return (
    <div className="space-y-8">
      {/* Header */}
      <section className="flex flex-wrap items-center justify-between gap-4 rounded-3xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8 dark:border-slate-800 dark:bg-slate-900/70">
        <div>
          <p className="text-xs font-medium uppercase tracking-wide text-indigo-600 dark:text-indigo-400">
            Student Profile
          </p>
          <h1 className="mt-1 text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl dark:text-white">
            {user?.full_name}
          </h1>
          <p className="mt-0.5 text-sm text-slate-500 dark:text-slate-400">{user?.email}</p>
        </div>

        <Link
          to="/onboarding"
          className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-indigo-700 dark:bg-indigo-500 dark:hover:bg-indigo-400"
        >
          <Edit3 className="h-4 w-4" aria-hidden="true" />
          {hasProfileData ? "Edit Profile" : "Complete Onboarding"}
        </Link>
      </section>

      {!hasProfileData ? (
        <section className="rounded-2xl border border-dashed border-slate-300 bg-white p-10 text-center dark:border-slate-700 dark:bg-slate-900/60">
          <h2 className="text-lg font-semibold text-slate-900 dark:text-white">
            Your profile is empty
          </h2>
          <p className="mx-auto mt-2 max-w-md text-sm text-slate-600 dark:text-slate-400">
            Complete the 4-step onboarding wizard to add your education, rated skills, interests,
            and learning goals.
          </p>
          <Link
            to="/onboarding"
            className="mt-5 inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700 dark:bg-indigo-500"
          >
            Start Onboarding
          </Link>
        </section>
      ) : (
        <div className="grid gap-6 lg:grid-cols-3">
          {/* Left 2 columns */}
          <div className="space-y-6 lg:col-span-2">
            {/* Education */}
            <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900/70">
              <h2 className="flex items-center gap-2 text-base font-semibold text-slate-900 dark:text-white">
                <GraduationCap className="h-5 w-5 text-indigo-600 dark:text-indigo-400" aria-hidden="true" />
                Education &amp; Academics
              </h2>
              <dl className="mt-4 grid gap-4 sm:grid-cols-2">
                <div>
                  <dt className="text-xs text-slate-500 dark:text-slate-400">Education Level</dt>
                  <dd className="mt-0.5 text-sm font-medium text-slate-900 dark:text-white">
                    {profile?.education_level || "Not specified"}
                  </dd>
                </div>
                <div>
                  <dt className="text-xs text-slate-500 dark:text-slate-400">Branch / Major</dt>
                  <dd className="mt-0.5 text-sm font-medium text-slate-900 dark:text-white">
                    {profile?.branch || profile?.degree_major || "Not specified"}
                  </dd>
                </div>
                <div>
                  <dt className="text-xs text-slate-500 dark:text-slate-400">Graduation Year</dt>
                  <dd className="mt-0.5 text-sm font-medium text-slate-900 dark:text-white">
                    {profile?.graduation_year || "Not specified"}
                  </dd>
                </div>
                <div>
                  <dt className="text-xs text-slate-500 dark:text-slate-400">CGPA / Marks</dt>
                  <dd className="mt-0.5 text-sm font-medium text-slate-900 dark:text-white">
                    {profile?.gpa !== null && profile?.gpa !== undefined
                      ? `${profile.gpa} / 10 CGPA`
                      : profile?.marks_percentage !== null && profile?.marks_percentage !== undefined
                        ? `${profile.marks_percentage}%`
                        : "Not specified"}
                  </dd>
                </div>
              </dl>

              {profile?.projects && profile.projects.length > 0 && (
                <div className="mt-6 border-t border-slate-100 pt-5 dark:border-slate-800">
                  <h3 className="text-sm font-semibold text-slate-900 dark:text-white">
                    Projects
                  </h3>
                  <div className="mt-3 space-y-3">
                    {profile.projects.map((proj, idx) => (
                      <article
                        key={`${proj.title}-${idx}`}
                        className="rounded-xl bg-slate-50 p-3.5 dark:bg-slate-800/50"
                      >
                        <div className="flex items-start justify-between gap-2">
                          <h4 className="text-sm font-semibold text-slate-900 dark:text-white">
                            {proj.title}
                          </h4>
                          {proj.url && (
                            <a
                              href={proj.url}
                              target="_blank"
                              rel="noreferrer"
                              className="inline-flex items-center gap-1 text-xs font-medium text-indigo-600 hover:underline dark:text-indigo-400"
                            >
                              Link <ExternalLink className="h-3 w-3" aria-hidden="true" />
                            </a>
                          )}
                        </div>
                        {proj.description && (
                          <p className="mt-1 text-xs text-slate-600 dark:text-slate-400">
                            {proj.description}
                          </p>
                        )}
                        {proj.tech_stack?.length > 0 && (
                          <div className="mt-2 flex flex-wrap gap-1.5">
                            {proj.tech_stack.map((tech) => (
                              <span
                                key={tech}
                                className="rounded bg-white px-2 py-0.5 text-[11px] font-medium text-slate-600 shadow-sm dark:bg-slate-900 dark:text-slate-300"
                              >
                                {tech}
                              </span>
                            ))}
                          </div>
                        )}
                      </article>
                    ))}
                  </div>
                </div>
              )}
            </section>

            {/* Skills */}
            <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900/70">
              <h2 className="flex items-center gap-2 text-base font-semibold text-slate-900 dark:text-white">
                <Wrench className="h-5 w-5 text-indigo-600 dark:text-indigo-400" aria-hidden="true" />
                Rated Skills ({ratedSkills.length})
              </h2>
              {ratedSkills.length === 0 ? (
                <p className="mt-3 text-sm text-slate-500 dark:text-slate-400">
                  No skills saved yet.
                </p>
              ) : (
                <div className="mt-4 grid gap-3 sm:grid-cols-2">
                  {ratedSkills.map((skill, idx) => (
                    <div
                      key={`${skill.slug || skill.name}-${idx}`}
                      className="rounded-xl border border-slate-100 bg-slate-50 p-3 dark:border-slate-800 dark:bg-slate-800/50"
                    >
                      <div className="flex items-center justify-between text-sm">
                        <span className="font-medium text-slate-900 dark:text-white">
                          {skill.name}
                        </span>
                        <span className="font-mono text-xs font-semibold text-indigo-600 dark:text-indigo-400">
                          {skill.level}/5
                        </span>
                      </div>
                      <div className="mt-2 flex gap-1">
                        {[1, 2, 3, 4, 5].map((dot) => (
                          <span
                            key={dot}
                            className={`h-1.5 flex-1 rounded-full ${
                              dot <= skill.level
                                ? "bg-indigo-600 dark:bg-indigo-400"
                                : "bg-slate-200 dark:bg-slate-700"
                            }`}
                          />
                        ))}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </section>
          </div>

          {/* Right column */}
          <div className="space-y-6">
            {/* Interests & Work Style */}
            <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900/70">
              <h2 className="flex items-center gap-2 text-base font-semibold text-slate-900 dark:text-white">
                <Heart className="h-5 w-5 text-indigo-600 dark:text-indigo-400" aria-hidden="true" />
                Interests &amp; Work Style
              </h2>
              <div className="mt-4 space-y-4">
                <div>
                  <p className="text-xs font-medium text-slate-500 dark:text-slate-400">
                    Interests
                  </p>
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    {(profile?.interests || []).map((item) => (
                      <span
                        key={item}
                        className="rounded-full bg-indigo-50 px-2.5 py-1 text-xs font-medium capitalize text-indigo-700 dark:bg-indigo-500/15 dark:text-indigo-300"
                      >
                        {item}
                      </span>
                    ))}
                  </div>
                </div>
                {profile?.preferred_domains && profile.preferred_domains.length > 0 && (
                  <div>
                    <p className="text-xs font-medium text-slate-500 dark:text-slate-400">
                      Preferred Domains
                    </p>
                    <div className="mt-2 flex flex-wrap gap-1.5">
                      {profile.preferred_domains.map((domain) => (
                        <span
                          key={domain}
                          className="rounded-full bg-sky-50 px-2.5 py-1 text-xs font-medium text-sky-700 dark:bg-sky-500/15 dark:text-sky-300"
                        >
                          {domain}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
                {profile?.work_style && profile.work_style.length > 0 && (
                  <div>
                    <p className="text-xs font-medium text-slate-500 dark:text-slate-400">
                      Work Style
                    </p>
                    <div className="mt-2 flex flex-wrap gap-1.5">
                      {profile.work_style.map((style) => (
                        <span
                          key={style}
                          className="rounded-full bg-emerald-50 px-2.5 py-1 text-xs font-medium text-emerald-700 dark:bg-emerald-500/15 dark:text-emerald-300"
                        >
                          {style}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </section>

            {/* Goals */}
            <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900/70">
              <h2 className="flex items-center gap-2 text-base font-semibold text-slate-900 dark:text-white">
                <Target className="h-5 w-5 text-indigo-600 dark:text-indigo-400" aria-hidden="true" />
                Goals &amp; Pace
              </h2>
              <p className="mt-3 text-sm leading-relaxed text-slate-600 dark:text-slate-300">
                {profile?.career_goals || "No career goals added yet."}
              </p>
              <div className="mt-4 inline-flex items-center gap-2 rounded-xl bg-slate-100 px-3 py-1.5 text-xs font-semibold text-slate-700 dark:bg-slate-800 dark:text-slate-200">
                <Clock className="h-3.5 w-3.5 text-indigo-600 dark:text-indigo-400" aria-hidden="true" />
                {profile?.hours_per_week || 0} learning hours / week
              </div>
            </section>

            {/* Top Recommendations Preview */}
            <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900/70">
              <div className="flex items-center justify-between gap-2">
                <h2 className="flex items-center gap-2 text-base font-semibold text-slate-900 dark:text-white">
                  <Sparkles className="h-5 w-5 text-indigo-600 dark:text-indigo-400" aria-hidden="true" />
                  Top Career Matches
                </h2>
                <Link
                  to="/recommendations"
                  className="text-xs font-semibold text-indigo-600 hover:underline dark:text-indigo-400"
                >
                  View Top 5
                </Link>
              </div>
              {recsLoading ? (
                <div className="mt-4 flex items-center gap-2 text-xs text-slate-500">
                  <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
                  Scoring careers...
                </div>
              ) : recs.length === 0 ? (
                <p className="mt-3 text-xs text-slate-500 dark:text-slate-400">
                  Add skills to preview personalized career matches.
                </p>
              ) : (
                <ul className="mt-4 space-y-3">
                  {recs.map((rec) => (
                    <li key={rec.career_slug}>
                      <Link
                        to={`/careers/${rec.career_slug}`}
                        className="block rounded-xl bg-slate-50 p-3 transition-colors hover:bg-indigo-50 dark:bg-slate-800/50 dark:hover:bg-indigo-500/10"
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="text-sm font-semibold text-slate-900 dark:text-white">
                            #{rec.rank} {rec.career_title}
                          </span>
                          <span className="rounded-full bg-emerald-50 px-2 py-0.5 text-xs font-semibold text-emerald-700 dark:bg-emerald-500/15 dark:text-emerald-300">
                            {rec.match_score}%
                          </span>
                        </div>
                        <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                          {rec.domain} · {rec.demand_trend}
                        </p>
                      </Link>
                    </li>
                  ))}
                </ul>
              )}
            </section>
          </div>
        </div>
      )}

      {/* Danger Zone */}
      <section className="rounded-2xl border border-rose-200 bg-rose-50/50 p-6 dark:border-rose-500/30 dark:bg-rose-500/5">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h2 className="text-base font-semibold text-rose-800 dark:text-rose-300">
              Delete Account
            </h2>
            <p className="mt-0.5 text-xs text-rose-700/80 dark:text-rose-300/80">
              Permanently deletes your account, profile, roadmaps, resume analyses, and chat history.
            </p>
          </div>
          <button
            type="button"
            onClick={() => setShowDeleteModal(true)}
            className="inline-flex items-center gap-2 rounded-xl border border-rose-300 bg-white px-4 py-2 text-sm font-semibold text-rose-700 transition-colors hover:bg-rose-600 hover:text-white dark:border-rose-500/40 dark:bg-slate-900 dark:text-rose-300 dark:hover:bg-rose-600 dark:hover:text-white"
          >
            <Trash2 className="h-4 w-4" aria-hidden="true" />
            Delete Account
          </button>
        </div>
      </section>

      {showDeleteModal && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="delete-modal-title"
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4 backdrop-blur-sm"
        >
          <div className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-6 shadow-xl dark:border-slate-800 dark:bg-slate-900">
            <div className="flex items-center gap-3 text-rose-600 dark:text-rose-400">
              <AlertTriangle className="h-6 w-6" aria-hidden="true" />
              <h3 id="delete-modal-title" className="text-lg font-semibold">
                Delete your account?
              </h3>
            </div>
            <p className="mt-3 text-sm text-slate-600 dark:text-slate-300">
              This action is permanent and cannot be undone. All your profile data and saved items
              will be erased immediately.
            </p>
            {deleteError && (
              <p className="mt-3 text-xs font-medium text-rose-600 dark:text-rose-400">
                {deleteError}
              </p>
            )}
            <div className="mt-6 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setShowDeleteModal(false)}
                disabled={deleting}
                className="rounded-xl border border-slate-200 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={() => void handleConfirmDelete()}
                disabled={deleting}
                className="inline-flex items-center gap-2 rounded-xl bg-rose-600 px-4 py-2 text-sm font-semibold text-white hover:bg-rose-700 disabled:opacity-60"
              >
                {deleting && <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />}
                {deleting ? "Deleting..." : "Yes, delete everything"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
