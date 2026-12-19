import { Plus, Search, X } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { searchSkills, type RatedSkill, type SkillItem } from "../services/api";

const LEVEL_LABELS: Record<number, string> = {
  1: "Beginner",
  2: "Basic",
  3: "Intermediate",
  4: "Advanced",
  5: "Expert",
};

interface SkillPickerProps {
  value: RatedSkill[];
  onChange: (next: RatedSkill[]) => void;
}

export function SkillPicker({ value, onChange }: SkillPickerProps) {
  const [query, setQuery] = useState("");
  const [suggestions, setSuggestions] = useState<SkillItem[]>([]);
  const [isOpen, setIsOpen] = useState(false);
  const [isSearching, setIsSearching] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const handleOutsideClick = (event: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(event.target as Node)) {
        setIsOpen(false);
      }
    };
    document.addEventListener("mousedown", handleOutsideClick);
    return () => document.removeEventListener("mousedown", handleOutsideClick);
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    const timer = window.setTimeout(async () => {
      setIsSearching(true);
      try {
        const items = await searchSkills(query, controller.signal);
        const selectedKeys = new Set(
          value.map((s) => (s.slug || s.name).toLowerCase()),
        );
        setSuggestions(
          items
            .filter(
              (item) =>
                !selectedKeys.has(item.slug.toLowerCase()) &&
                !selectedKeys.has(item.name.toLowerCase()),
            )
            .slice(0, 8),
        );
      } catch {
        if (!controller.signal.aborted) {
          setSuggestions([]);
        }
      } finally {
        if (!controller.signal.aborted) {
          setIsSearching(false);
        }
      }
    }, 180);

    return () => {
      window.clearTimeout(timer);
      controller.abort();
    };
  }, [query, value]);

  const addSkill = (item: SkillItem) => {
    onChange([...value, { slug: item.slug, name: item.name, level: 3 }]);
    setQuery("");
    setIsOpen(false);
  };

  const addCustomSkill = () => {
    const cleaned = query.trim();
    if (!cleaned) {
      return;
    }
    const alreadyExists = value.some(
      (s) => s.name.toLowerCase() === cleaned.toLowerCase(),
    );
    if (!alreadyExists) {
      onChange([...value, { slug: null, name: cleaned, level: 3 }]);
    }
    setQuery("");
    setIsOpen(false);
  };

  const updateLevel = (index: number, level: number) => {
    const updated = value.map((item, idx) =>
      idx === index ? { ...item, level } : item,
    );
    onChange(updated);
  };

  const removeSkill = (index: number) => {
    onChange(value.filter((_, idx) => idx !== index));
  };

  return (
    <div className="space-y-5">
      <div ref={containerRef} className="relative">
        <label htmlFor="skill-search" className="block text-sm font-medium text-slate-700 dark:text-slate-200">
          Search &amp; add skills (supports aliases like &quot;JS&quot;, &quot;k8s&quot;, &quot;sklearn&quot;)
        </label>
        <div className="relative mt-2">
          <Search
            className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400"
            aria-hidden="true"
          />
          <input
            id="skill-search"
            type="text"
            value={query}
            onFocus={() => setIsOpen(true)}
            onChange={(event) => {
              setQuery(event.target.value);
              setIsOpen(true);
            }}
            onKeyDown={(event) => {
              if (event.key === "Enter") {
                event.preventDefault();
                if (suggestions.length > 0) {
                  addSkill(suggestions[0]);
                } else {
                  addCustomSkill();
                }
              }
            }}
            placeholder="Type a skill (e.g., Python, React, SQL, Docker)..."
            className="w-full rounded-xl border border-slate-200 bg-white py-2.5 pl-10 pr-4 text-sm text-slate-900 shadow-sm outline-none transition focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/20 dark:border-slate-700 dark:bg-slate-900 dark:text-white"
          />
        </div>

        {isOpen && (
          <div className="absolute z-20 mt-2 max-h-64 w-full overflow-y-auto rounded-xl border border-slate-200 bg-white p-1.5 shadow-lg dark:border-slate-700 dark:bg-slate-900">
            {isSearching && (
              <p className="px-3 py-2 text-xs text-slate-500 dark:text-slate-400">
                Searching skills taxonomy...
              </p>
            )}

            {!isSearching &&
              suggestions.map((item) => (
                <button
                  key={item.slug}
                  type="button"
                  onClick={() => addSkill(item)}
                  className="flex w-full items-center justify-between rounded-lg px-3 py-2 text-left text-sm transition-colors hover:bg-indigo-50 dark:hover:bg-indigo-500/15"
                >
                  <div>
                    <span className="font-medium text-slate-900 dark:text-white">
                      {item.name}
                    </span>
                    {item.aliases.length > 0 && (
                      <span className="ml-2 text-xs text-slate-400">
                        ({item.aliases.slice(0, 2).join(", ")})
                      </span>
                    )}
                  </div>
                  <span className="rounded-md bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-600 dark:bg-slate-800 dark:text-slate-300">
                    {item.category}
                  </span>
                </button>
              ))}

            {!isSearching && query.trim() && suggestions.length === 0 && (
              <button
                type="button"
                onClick={addCustomSkill}
                className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-left text-sm text-indigo-700 hover:bg-indigo-50 dark:text-indigo-300 dark:hover:bg-indigo-500/15"
              >
                <Plus className="h-4 w-4" aria-hidden="true" />
                Add &quot;{query.trim()}&quot; as a custom skill
              </button>
            )}
          </div>
        )}
      </div>

      {value.length === 0 ? (
        <div className="rounded-xl border border-dashed border-slate-300 bg-slate-50 px-4 py-8 text-center text-sm text-slate-500 dark:border-slate-700 dark:bg-slate-900/50 dark:text-slate-400">
          No skills added yet. Search above to pick skills and rate your comfort level from 1 to 5.
        </div>
      ) : (
        <ul className="space-y-3">
          {value.map((skill, index) => (
            <li
              key={`${skill.slug || skill.name}-${index}`}
              className="flex flex-col gap-3 rounded-xl border border-slate-200 bg-white p-3.5 shadow-sm sm:flex-row sm:items-center sm:justify-between dark:border-slate-800 dark:bg-slate-900/70"
            >
              <div className="flex items-center justify-between sm:justify-start sm:gap-3">
                <span className="font-medium text-slate-900 dark:text-white">{skill.name}</span>
                <span className="rounded-full bg-indigo-50 px-2.5 py-0.5 text-[11px] font-medium text-indigo-700 dark:bg-indigo-500/15 dark:text-indigo-300">
                  {LEVEL_LABELS[skill.level] || "Intermediate"} ({skill.level}/5)
                </span>
              </div>

              <div className="flex items-center justify-between gap-3">
                <div className="flex items-center gap-1" role="group" aria-label={`Rate ${skill.name}`}>
                  {[1, 2, 3, 4, 5].map((rating) => (
                    <button
                      key={rating}
                      type="button"
                      onClick={() => updateLevel(index, rating)}
                      aria-label={`Set ${skill.name} level to ${rating}`}
                      aria-pressed={skill.level === rating}
                      className={`h-8 w-8 rounded-lg text-xs font-semibold transition-colors ${
                        rating <= skill.level
                          ? "bg-indigo-600 text-white dark:bg-indigo-500"
                          : "bg-slate-100 text-slate-500 hover:bg-slate-200 dark:bg-slate-800 dark:text-slate-400 dark:hover:bg-slate-700"
                      }`}
                    >
                      {rating}
                    </button>
                  ))}
                </div>

                <button
                  type="button"
                  onClick={() => removeSkill(index)}
                  aria-label={`Remove ${skill.name}`}
                  className="inline-flex h-8 w-8 items-center justify-center rounded-lg text-slate-400 transition-colors hover:bg-rose-50 hover:text-rose-600 dark:hover:bg-rose-500/15 dark:hover:text-rose-400"
                >
                  <X className="h-4 w-4" aria-hidden="true" />
                </button>
              </div>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
