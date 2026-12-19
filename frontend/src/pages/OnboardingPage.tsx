import {
  AlertCircle,
  ArrowLeft,
  ArrowRight,
  Check,
  GraduationCap,
  Heart,
  Loader2,
  Plus,
  Target,
  Trash2,
  Wrench,
} from "lucide-react";
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { SkillPicker } from "../components/SkillPicker";
import { useAuth } from "../context/AuthContext";
import { ApiError, type RatedSkill, type StudentProject } from "../services/api";

const STEPS = [
  { id: 0, label: "Education", icon: GraduationCap },
  { id: 1, label: "Skills", icon: Wrench },
  { id: 2, label: "Interests", icon: Heart },
  { id: 3, label: "Goals", icon: Target },
];

const EDUCATION_LEVELS = [
  "High School",
  "Diploma",
  "Undergraduate (B.Tech / B.E. / B.Sc / BCA)",
  "Postgraduate (M.Tech / M.Sc / MCA / MBA)",
  "PhD / Research Scholar",
  "Self-taught / Bootcamp",
];

const CURATED_INTERESTS = [
  "analytics",
  "AI & machine learning",
  "web apps",
  "mobile apps",
  "cloud infrastructure",
  "cybersecurity",
  "data modeling",
  "UI design",
  "user research",
  "product strategy",
  "automation",
  "robotics",
  "problem solving",
  "storytelling",
  "systems architecture",
];

const WORK_STYLES = [
  "Analytical & data-driven",
  "Hands-on building",
  "Collaborative team player",
  "Independent deep work",
  "Creative & visual craft",
  "Research & experimentation",
  "Strategic & cross-functional",
  "Structured & reliability-focused",
];

const DOMAIN_OPTIONS = [
  "Data & Analytics",
  "AI & Machine Learning",
  "Data & Engineering",
  "Software Engineering",
  "Mobile Engineering",
  "Cybersecurity",
  "Cloud & Infrastructure",
  "Design & Product",
  "Product & Strategy",
  "Hardware & Emerging",
];

export function OnboardingPage() {
  const { profile, saveProfile } = useAuth();
  const navigate = useNavigate();

  const [step, setStep] = useState(0);
  const [educationLevel, setEducationLevel] = useState("");
  const [branch, setBranch] = useState("");
  const [graduationYear, setGraduationYear] = useState("");
  const [gpa, setGpa] = useState("");
  const [marksPercentage, setMarksPercentage] = useState("");
  const [projects, setProjects] = useState<StudentProject[]>([]);
  const [draftTitle, setDraftTitle] = useState("");
  const [draftDesc, setDraftDesc] = useState("");
  const [draftStack, setDraftStack] = useState("");
  const [draftUrl, setDraftUrl] = useState("");

  const [skills, setSkills] = useState<RatedSkill[]>([]);
  const [interests, setInterests] = useState<string[]>([]);
  const [customInterest, setCustomInterest] = useState("");
  const [workStyle, setWorkStyle] = useState<string[]>([]);
  const [preferredDomains, setPreferredDomains] = useState<string[]>([]);

  const [careerGoals, setCareerGoals] = useState("");
  const [experienceSummary, setExperienceSummary] = useState("");
  const [hoursPerWeek, setHoursPerWeek] = useState(10);

  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  // Hydrate form when editing an existing profile
  useEffect(() => {
    if (!profile) {
      return;
    }
    setEducationLevel(profile.education_level || "");
    setBranch(profile.branch || profile.degree_major || "");
    setGraduationYear(profile.graduation_year ? String(profile.graduation_year) : "");
    setGpa(profile.gpa !== null && profile.gpa !== undefined ? String(profile.gpa) : "");
    setMarksPercentage(
      profile.marks_percentage !== null && profile.marks_percentage !== undefined
        ? String(profile.marks_percentage)
        : "",
    );
    setProjects(profile.projects || []);
    setSkills(
      (profile.skills || []).map((item) =>
        typeof item === "string"
          ? { slug: null, name: item, level: 3 }
          : { slug: item.slug ?? null, name: item.name, level: item.level ?? 3 },
      ),
    );
    setInterests(profile.interests || []);
    setWorkStyle(profile.work_style || []);
    setPreferredDomains(profile.preferred_domains || []);
    setCareerGoals(profile.career_goals || "");
    setExperienceSummary(profile.experience_summary || "");
    setHoursPerWeek(profile.hours_per_week || 10);
  }, [profile]);

  const toggleItem = (list: string[], value: string, setter: (next: string[]) => void) => {
    setter(list.includes(value) ? list.filter((item) => item !== value) : [...list, value]);
  };

  const addCustomInterest = () => {
    const cleaned = customInterest.trim();
    if (!cleaned) {
      return;
    }
    if (!interests.some((item) => item.toLowerCase() === cleaned.toLowerCase())) {
      setInterests([...interests, cleaned]);
    }
    setCustomInterest("");
  };

  const addProject = () => {
    const title = draftTitle.trim();
    if (title.length < 2) {
      setError("Project title must be at least 2 characters.");
      return;
    }
    const url = draftUrl.trim();
    if (url && !url.startsWith("http://") && !url.startsWith("https://")) {
      setError("Project URL must start with http:// or https://.");
      return;
    }
    const stack = draftStack
      .split(",")
      .map((item) => item.trim())
      .filter(Boolean);

    setProjects([
      ...projects,
      { title, description: draftDesc.trim(), tech_stack: stack, url: url || null },
    ]);
    setDraftTitle("");
    setDraftDesc("");
    setDraftStack("");
    setDraftUrl("");
    setError(null);
  };

  const validateCurrentStep = (): boolean => {
    setError(null);
    if (step === 0) {
      if (!educationLevel.trim()) {
        setError("Please select your current education level.");
        return false;
      }
      if (!branch.trim()) {
        setError("Please enter your branch or field of study.");
        return false;
      }
      if (graduationYear) {
        const yr = Number(graduationYear);
        if (!Number.isInteger(yr) || yr < 1990 || yr > 2040) {
          setError("Graduation year must be between 1990 and 2040.");
          return false;
        }
      }
      if (gpa) {
        const g = Number(gpa);
        if (Number.isNaN(g) || g < 0 || g > 10) {
          setError("CGPA must be between 0 and 10.");
          return false;
        }
      }
      if (marksPercentage) {
        const m = Number(marksPercentage);
        if (Number.isNaN(m) || m < 0 || m > 100) {
          setError("Marks percentage must be between 0 and 100.");
          return false;
        }
      }
    } else if (step === 1) {
      if (skills.length === 0) {
        setError("Please add at least one skill so we can analyze your career fit.");
        return false;
      }
    } else if (step === 2) {
      if (interests.length === 0) {
        setError("Please select or add at least one interest.");
        return false;
      }
    } else if (step === 3) {
      if (hoursPerWeek < 1 || hoursPerWeek > 80) {
        setError("Weekly learning hours must be between 1 and 80.");
        return false;
      }
    }
    return true;
  };

  const handleNext = () => {
    if (validateCurrentStep()) {
      setStep((prev) => Math.min(STEPS.length - 1, prev + 1));
    }
  };

  const handleFinish = async () => {
    if (!validateCurrentStep()) {
      return;
    }
    setSaving(true);
    setError(null);
    try {
      await saveProfile({
        education_level: educationLevel.trim() || null,
        branch: branch.trim() || null,
        degree_major: branch.trim() || null,
        graduation_year: graduationYear ? Number(graduationYear) : null,
        gpa: gpa ? Number(gpa) : null,
        marks_percentage: marksPercentage ? Number(marksPercentage) : null,
        experience_summary: experienceSummary.trim() || null,
        skills,
        projects,
        interests,
        work_style: workStyle,
        preferred_domains: preferredDomains,
        career_goals: careerGoals.trim() || null,
        hours_per_week: hoursPerWeek,
      });
      navigate("/profile", { replace: true });
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Could not save your profile. Please review your entries and try again.",
      );
    } finally {
      setSaving(false);
    }
  };

  const progressPct = ((step + 1) / STEPS.length) * 100;

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div className="space-y-2">
        <h1 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
          Student Profile Onboarding
        </h1>
        <p className="text-sm text-slate-600 dark:text-slate-400">
          Complete these 4 steps so CareerCompass AI can match you purely on skills, interests,
          coursework, and goals.
        </p>
      </div>

      {/* Progress Bar & Step Indicators */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900/70">
        <div className="mb-3 flex items-center justify-between text-xs font-medium text-slate-500 dark:text-slate-400">
          <span>
            Step {step + 1} of {STEPS.length}: {STEPS[step].label}
          </span>
          <span>{Math.round(progressPct)}% complete</span>
        </div>
        <div className="h-2 w-full overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
          <div
            className="h-full rounded-full bg-gradient-to-r from-indigo-600 to-sky-500 transition-all duration-300"
            style={{ width: `${progressPct}%` }}
          />
        </div>

        <ol className="mt-4 grid grid-cols-4 gap-2">
          {STEPS.map((item) => {
            const Icon = item.icon;
            const isActive = item.id === step;
            const isDone = item.id < step;
            return (
              <li key={item.id}>
                <button
                  type="button"
                  onClick={() => item.id <= step && setStep(item.id)}
                  className={`flex w-full items-center justify-center gap-1.5 rounded-xl px-2 py-2 text-xs font-semibold transition-colors ${
                    isActive
                      ? "bg-indigo-600 text-white dark:bg-indigo-500"
                      : isDone
                        ? "bg-emerald-50 text-emerald-700 hover:bg-emerald-100 dark:bg-emerald-500/15 dark:text-emerald-300"
                        : "bg-slate-50 text-slate-400 dark:bg-slate-800/60 dark:text-slate-500"
                  }`}
                >
                  {isDone ? (
                    <Check className="h-3.5 w-3.5" aria-hidden="true" />
                  ) : (
                    <Icon className="h-3.5 w-3.5" aria-hidden="true" />
                  )}
                  <span className="hidden sm:inline">{item.label}</span>
                </button>
              </li>
            );
          })}
        </ol>
      </div>

      {/* Step Card */}
      <section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8 dark:border-slate-800 dark:bg-slate-900/70">
        {error && (
          <div
            role="alert"
            className="mb-6 flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800 dark:border-rose-500/30 dark:bg-rose-500/10 dark:text-rose-300"
          >
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
            <span>{error}</span>
          </div>
        )}

        {step === 0 && (
          <div className="space-y-6">
            <div>
              <h2 className="text-xl font-semibold text-slate-900 dark:text-white">
                Education &amp; Academic Projects
              </h2>
              <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
                Tell us about your academic background and any projects you&apos;ve built.
              </p>
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div className="sm:col-span-2">
                <label
                  htmlFor="edu-level"
                  className="block text-sm font-medium text-slate-700 dark:text-slate-200"
                >
                  Education Level *
                </label>
                <select
                  id="edu-level"
                  value={educationLevel}
                  onChange={(event) => setEducationLevel(event.target.value)}
                  className="mt-1.5 w-full rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-sm text-slate-900 outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/20 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
                >
                  <option value="">Select education level...</option>
                  {EDUCATION_LEVELS.map((level) => (
                    <option key={level} value={level}>
                      {level}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label
                  htmlFor="edu-branch"
                  className="block text-sm font-medium text-slate-700 dark:text-slate-200"
                >
                  Branch / Major *
                </label>
                <input
                  id="edu-branch"
                  type="text"
                  value={branch}
                  onChange={(event) => setBranch(event.target.value)}
                  placeholder="e.g., AI & Data Science"
                  className="mt-1.5 w-full rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-sm text-slate-900 outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/20 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
                />
              </div>

              <div>
                <label
                  htmlFor="edu-year"
                  className="block text-sm font-medium text-slate-700 dark:text-slate-200"
                >
                  Graduation Year
                </label>
                <input
                  id="edu-year"
                  type="number"
                  min={1990}
                  max={2040}
                  value={graduationYear}
                  onChange={(event) => setGraduationYear(event.target.value)}
                  placeholder="2027"
                  className="mt-1.5 w-full rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-sm text-slate-900 outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/20 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
                />
              </div>

              <div>
                <label
                  htmlFor="edu-gpa"
                  className="block text-sm font-medium text-slate-700 dark:text-slate-200"
                >
                  CGPA (0–10 scale)
                </label>
                <input
                  id="edu-gpa"
                  type="number"
                  step="0.01"
                  min={0}
                  max={10}
                  value={gpa}
                  onChange={(event) => setGpa(event.target.value)}
                  placeholder="e.g., 8.6"
                  className="mt-1.5 w-full rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-sm text-slate-900 outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/20 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
                />
              </div>

              <div>
                <label
                  htmlFor="edu-marks"
                  className="block text-sm font-medium text-slate-700 dark:text-slate-200"
                >
                  Or Marks Percentage (%)
                </label>
                <input
                  id="edu-marks"
                  type="number"
                  step="0.1"
                  min={0}
                  max={100}
                  value={marksPercentage}
                  onChange={(event) => setMarksPercentage(event.target.value)}
                  placeholder="e.g., 86.5"
                  className="mt-1.5 w-full rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-sm text-slate-900 outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/20 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
                />
              </div>
            </div>

            <div className="space-y-3 border-t border-slate-200 pt-5 dark:border-slate-800">
              <h3 className="text-sm font-semibold text-slate-900 dark:text-white">
                Projects (optional)
              </h3>
              <div className="grid gap-3 rounded-2xl bg-slate-50 p-4 sm:grid-cols-2 dark:bg-slate-800/50">
                <input
                  type="text"
                  value={draftTitle}
                  onChange={(event) => setDraftTitle(event.target.value)}
                  placeholder="Project title"
                  className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-950 dark:text-white"
                />
                <input
                  type="text"
                  value={draftStack}
                  onChange={(event) => setDraftStack(event.target.value)}
                  placeholder="Tech stack (comma-separated)"
                  className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-950 dark:text-white"
                />
                <input
                  type="text"
                  value={draftDesc}
                  onChange={(event) => setDraftDesc(event.target.value)}
                  placeholder="Short description of what you built"
                  className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm sm:col-span-2 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
                />
                <input
                  type="url"
                  value={draftUrl}
                  onChange={(event) => setDraftUrl(event.target.value)}
                  placeholder="https://github.com/... (optional)"
                  className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-950 dark:text-white"
                />
                <button
                  type="button"
                  onClick={addProject}
                  className="inline-flex items-center justify-center gap-1.5 rounded-lg bg-slate-900 px-3 py-2 text-sm font-medium text-white hover:bg-slate-700 dark:bg-indigo-500 dark:hover:bg-indigo-400"
                >
                  <Plus className="h-4 w-4" aria-hidden="true" />
                  Add project
                </button>
              </div>

              {projects.length > 0 && (
                <ul className="space-y-2">
                  {projects.map((proj, idx) => (
                    <li
                      key={`${proj.title}-${idx}`}
                      className="flex items-start justify-between gap-3 rounded-xl border border-slate-200 p-3 dark:border-slate-800"
                    >
                      <div>
                        <p className="text-sm font-semibold text-slate-900 dark:text-white">
                          {proj.title}
                        </p>
                        {proj.description && (
                          <p className="mt-0.5 text-xs text-slate-600 dark:text-slate-400">
                            {proj.description}
                          </p>
                        )}
                        {proj.tech_stack.length > 0 && (
                          <div className="mt-1.5 flex flex-wrap gap-1.5">
                            {proj.tech_stack.map((tech) => (
                              <span
                                key={tech}
                                className="rounded bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-600 dark:bg-slate-800 dark:text-slate-300"
                              >
                                {tech}
                              </span>
                            ))}
                          </div>
                        )}
                      </div>
                      <button
                        type="button"
                        onClick={() => setProjects(projects.filter((_, i) => i !== idx))}
                        aria-label={`Remove ${proj.title}`}
                        className="rounded-lg p-1.5 text-slate-400 hover:bg-rose-50 hover:text-rose-600 dark:hover:bg-rose-500/15 dark:hover:text-rose-400"
                      >
                        <Trash2 className="h-4 w-4" aria-hidden="true" />
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        )}

        {step === 1 && (
          <div className="space-y-5">
            <div>
              <h2 className="text-xl font-semibold text-slate-900 dark:text-white">
                Skills &amp; Self-Rating
              </h2>
              <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
                Add skills from our 195-skill taxonomy and rate your proficiency from 1 (Beginner)
                to 5 (Expert).
              </p>
            </div>
            <SkillPicker value={skills} onChange={setSkills} />
          </div>
        )}

        {step === 2 && (
          <div className="space-y-6">
            <div>
              <h2 className="text-xl font-semibold text-slate-900 dark:text-white">
                Interests, Domains &amp; Work Style
              </h2>
              <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
                Choose topics you enjoy working on and how you prefer to collaborate.
              </p>
            </div>

            <div className="space-y-2.5">
              <p className="text-sm font-medium text-slate-700 dark:text-slate-200">
                Interests *
              </p>
              <div className="flex flex-wrap gap-2">
                {CURATED_INTERESTS.map((item) => {
                  const selected = interests.includes(item);
                  return (
                    <button
                      key={item}
                      type="button"
                      onClick={() => toggleItem(interests, item, setInterests)}
                      className={`rounded-full px-3.5 py-1.5 text-xs font-medium capitalize transition-colors ${
                        selected
                          ? "bg-indigo-600 text-white dark:bg-indigo-500"
                          : "border border-slate-200 bg-white text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200 dark:hover:bg-slate-700"
                      }`}
                    >
                      {item}
                    </button>
                  );
                })}
              </div>
              <div className="flex gap-2 pt-1">
                <input
                  type="text"
                  value={customInterest}
                  onChange={(event) => setCustomInterest(event.target.value)}
                  onKeyDown={(event) => {
                    if (event.key === "Enter") {
                      event.preventDefault();
                      addCustomInterest();
                    }
                  }}
                  placeholder="Add custom interest..."
                  className="flex-1 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-sm dark:border-slate-700 dark:bg-slate-950 dark:text-white"
                />
                <button
                  type="button"
                  onClick={addCustomInterest}
                  className="rounded-xl border border-slate-200 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
                >
                  Add
                </button>
              </div>
            </div>

            <div className="space-y-2.5">
              <p className="text-sm font-medium text-slate-700 dark:text-slate-200">
                Preferred Career Domains
              </p>
              <div className="flex flex-wrap gap-2">
                {DOMAIN_OPTIONS.map((domain) => {
                  const selected = preferredDomains.includes(domain);
                  return (
                    <button
                      key={domain}
                      type="button"
                      onClick={() => toggleItem(preferredDomains, domain, setPreferredDomains)}
                      className={`rounded-full px-3.5 py-1.5 text-xs font-medium transition-colors ${
                        selected
                          ? "bg-sky-600 text-white dark:bg-sky-500"
                          : "border border-slate-200 bg-white text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200 dark:hover:bg-slate-700"
                      }`}
                    >
                      {domain}
                    </button>
                  );
                })}
              </div>
            </div>

            <div className="space-y-2.5">
              <p className="text-sm font-medium text-slate-700 dark:text-slate-200">
                Preferred Work Style
              </p>
              <div className="flex flex-wrap gap-2">
                {WORK_STYLES.map((style) => {
                  const selected = workStyle.includes(style);
                  return (
                    <button
                      key={style}
                      type="button"
                      onClick={() => toggleItem(workStyle, style, setWorkStyle)}
                      className={`rounded-full px-3.5 py-1.5 text-xs font-medium transition-colors ${
                        selected
                          ? "bg-emerald-600 text-white dark:bg-emerald-500"
                          : "border border-slate-200 bg-white text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200 dark:hover:bg-slate-700"
                      }`}
                    >
                      {style}
                    </button>
                  );
                })}
              </div>
            </div>
          </div>
        )}

        {step === 3 && (
          <div className="space-y-6">
            <div>
              <h2 className="text-xl font-semibold text-slate-900 dark:text-white">
                Career Goals &amp; Learning Pace
              </h2>
              <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
                Share where you want to go and how many hours per week you can dedicate.
              </p>
            </div>

            <div>
              <label
                htmlFor="career-goals"
                className="block text-sm font-medium text-slate-700 dark:text-slate-200"
              >
                Career Goals
              </label>
              <textarea
                id="career-goals"
                rows={4}
                value={careerGoals}
                onChange={(event) => setCareerGoals(event.target.value)}
                placeholder="e.g., Land an ML Engineering internship next summer and build deployed AI projects."
                className="mt-1.5 w-full rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-sm text-slate-900 outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/20 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
              />
            </div>

            <div>
              <label
                htmlFor="exp-summary"
                className="block text-sm font-medium text-slate-700 dark:text-slate-200"
              >
                Experience / Coursework Summary (optional)
              </label>
              <textarea
                id="exp-summary"
                rows={3}
                value={experienceSummary}
                onChange={(event) => setExperienceSummary(event.target.value)}
                placeholder="e.g., Teaching assistant for Data Structures, hackathon finalist, coursework in DBMS & ML."
                className="mt-1.5 w-full rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-sm text-slate-900 outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/20 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
              />
            </div>

            <div className="space-y-2 rounded-2xl bg-slate-50 p-4 dark:bg-slate-800/50">
              <div className="flex items-center justify-between">
                <label
                  htmlFor="weekly-hours"
                  className="text-sm font-medium text-slate-700 dark:text-slate-200"
                >
                  Weekly Learning Hours
                </label>
                <span className="rounded-lg bg-indigo-50 px-2.5 py-1 font-mono text-sm font-semibold text-indigo-700 dark:bg-indigo-500/15 dark:text-indigo-300">
                  {hoursPerWeek} hrs / week
                </span>
              </div>
              <input
                id="weekly-hours"
                type="range"
                min={1}
                max={40}
                value={hoursPerWeek}
                onChange={(event) => setHoursPerWeek(Number(event.target.value))}
                className="w-full accent-indigo-600"
              />
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Used to pace future personalized learning roadmaps realistically.
              </p>
            </div>

            <div className="grid grid-cols-3 gap-3 rounded-2xl border border-slate-200 p-4 text-center text-xs dark:border-slate-800">
              <div>
                <p className="text-slate-500 dark:text-slate-400">Branch</p>
                <p className="mt-1 font-semibold text-slate-900 dark:text-white">
                  {branch || "—"}
                </p>
              </div>
              <div>
                <p className="text-slate-500 dark:text-slate-400">Skills Rated</p>
                <p className="mt-1 font-semibold text-slate-900 dark:text-white">
                  {skills.length}
                </p>
              </div>
              <div>
                <p className="text-slate-500 dark:text-slate-400">Interests</p>
                <p className="mt-1 font-semibold text-slate-900 dark:text-white">
                  {interests.length}
                </p>
              </div>
            </div>
          </div>
        )}

        {/* Navigation Controls */}
        <div className="mt-8 flex items-center justify-between border-t border-slate-200 pt-5 dark:border-slate-800">
          <button
            type="button"
            onClick={() => {
              setError(null);
              setStep((prev) => Math.max(0, prev - 1));
            }}
            disabled={step === 0 || saving}
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-4 py-2 text-sm font-medium text-slate-700 transition-colors hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-50 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200 dark:hover:bg-slate-700"
          >
            <ArrowLeft className="h-4 w-4" aria-hidden="true" />
            Back
          </button>

          {step < STEPS.length - 1 ? (
            <button
              type="button"
              onClick={handleNext}
              className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-600 px-5 py-2 text-sm font-semibold text-white transition-colors hover:bg-indigo-700 dark:bg-indigo-500 dark:hover:bg-indigo-400"
            >
              Next step
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </button>
          ) : (
            <button
              type="button"
              onClick={() => void handleFinish()}
              disabled={saving}
              className="inline-flex items-center gap-2 rounded-xl bg-emerald-600 px-5 py-2 text-sm font-semibold text-white transition-colors hover:bg-emerald-700 disabled:cursor-not-allowed disabled:opacity-60 dark:bg-emerald-500 dark:hover:bg-emerald-400"
            >
              {saving ? (
                <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
              ) : (
                <Check className="h-4 w-4" aria-hidden="true" />
              )}
              {saving ? "Saving profile..." : "Save & View Profile"}
            </button>
          )}
        </div>
      </section>
    </div>
  );
}
