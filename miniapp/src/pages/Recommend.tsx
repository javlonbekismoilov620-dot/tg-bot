import { AnimatePresence, motion } from "framer-motion";
import { useState } from "react";
import { useNavigate } from "react-router-dom";

import { useCategories, useMe, useRecommend } from "../api/hooks";
import type { Recommendation, RecommendIn } from "../api/types";
import { authorsLine } from "../lib/format";
import { push } from "../lib/notices";
import { haptic } from "../lib/telegram";
import { T } from "../texts";
import { BookCover } from "../ui/books";
import { Empty } from "../ui/feedback";
import { SparkIcon } from "../ui/Icons";
import { Page } from "../ui/layout";
import { Button, Card, ProgressBar, Spinner, cx } from "../ui/primitives";

type Answers = Required<Pick<RecommendIn, "want" | "topic" | "length" | "mood">> & {
  category_id: number | null;
  topic_text: string | null;
};

const EMPTY: Answers = { want: "any", category_id: null, topic: "any", topic_text: null, length: "any", mood: "any" };

function Option({ label, active, onClick }: { label: string; active?: boolean; onClick: () => void }) {
  return (
    <motion.button
      type="button"
      whileTap={{ scale: 0.97 }}
      onClick={() => {
        haptic.select();
        onClick();
      }}
      className={cx(
        "glass w-full rounded-2xl px-4 py-3.5 text-left text-[15px] font-semibold",
        active && "ring-2 ring-[var(--accent)]",
      )}
    >
      {label}
    </motion.button>
  );
}

function note(result: Recommendation): string {
  if (result.source === "ai") return T.recommend.byAi;
  if (result.fallback_reason === "daily_limit") return T.recommend.byLimit;
  if (result.fallback_reason) return T.recommend.byFallback;
  return T.recommend.byRules;
}

export function RecommendPage() {
  const navigate = useNavigate();
  const categories = useCategories();
  const favorites = new Set(useMe().data?.favorite_categories.map((c) => c.id));
  const recommend = useRecommend();
  const [step, setStep] = useState(0); // 0 — kirish, 1–5 — savollar
  const [answers, setAnswers] = useState<Answers>(EMPTY);
  const [ownTopic, setOwnTopic] = useState<string | null>(null);
  const [result, setResult] = useState<Recommendation | null>(null);

  const run = (final: Answers, excludeRecent = false) => {
    setResult(null);
    recommend.mutate(
      { ...final, exclude_recent: excludeRecent },
      {
        onSuccess: (data) => {
          haptic.success();
          setResult(data);
        },
        onError: () => push(T.errorText, "error"),
      },
    );
  };

  const answer = (patch: Partial<Answers>) => {
    const next = { ...answers, ...patch };
    setAnswers(next);
    if (step === 5) run(next);
    else setStep(step + 1);
  };

  const restart = () => {
    setAnswers(EMPTY);
    setOwnTopic(null);
    setResult(null);
    recommend.reset();
    setStep(1);
  };

  const loading = recommend.isPending;
  const showResults = step === 5 && (loading || result);

  return (
    <Page title={T.recommend.title}>
      {step > 0 && !showResults && (
        <div className="mb-4 flex items-center gap-3 px-1">
          <ProgressBar value={(step / 5) * 100} className="flex-1" />
          <span className="text-[13px] font-semibold text-muted tabular-nums">{T.recommend.step(step)}</span>
        </div>
      )}

      <AnimatePresence mode="wait">
        <motion.div
          key={showResults ? "results" : step}
          initial={{ opacity: 0, x: 24 }}
          animate={{ opacity: 1, x: 0 }}
          exit={{ opacity: 0, x: -24 }}
          transition={{ duration: 0.2 }}
        >
          {step === 0 && (
            <Card strong className="p-5">
              <div className="flex size-12 items-center justify-center rounded-2xl bg-soft text-accent">
                <SparkIcon size={26} />
              </div>
              <p className="mt-4 text-[15px] leading-relaxed">{T.recommend.intro}</p>
              <p className="mt-3 text-[13px] leading-relaxed text-muted">{T.recommend.bonus}</p>
              <Button className="mt-5 w-full" onClick={() => setStep(1)}>
                {T.recommend.start}
              </Button>
            </Card>
          )}

          {step === 1 && (
            <Question title={T.recommend.questions.want}>
              {Object.entries(T.recommend.want).map(([value, label]) => (
                <Option key={value} label={label} onClick={() => answer({ want: value as Answers["want"] })} />
              ))}
              <Option label={`🤷 ${T.recommend.any}`} onClick={() => answer({ want: "any" })} />
            </Question>
          )}

          {step === 2 && (
            <Question title={T.recommend.questions.genre}>
              <div className="grid grid-cols-2 gap-2">
                {(categories.data ?? []).map((category) => (
                  <Option
                    key={category.id}
                    label={`${favorites.has(category.id) ? "⭐ " : ""}${category.emoji} ${category.name}`}
                    onClick={() => answer({ category_id: category.id })}
                  />
                ))}
              </div>
              <Option label={`🤷 ${T.recommend.any}`} onClick={() => answer({ category_id: null })} />
            </Question>
          )}

          {step === 3 && (
            <Question title={T.recommend.questions.topic}>
              {ownTopic === null ? (
                <>
                  {Object.entries(T.recommend.topic).map(([value, label]) => (
                    <Option
                      key={value}
                      label={label}
                      onClick={() => answer({ topic: value as Answers["topic"], topic_text: null })}
                    />
                  ))}
                  <Option label={`✍️ ${T.recommend.ownTopic}`} onClick={() => setOwnTopic("")} />
                  <Option label={`🤷 ${T.recommend.any}`} onClick={() => answer({ topic: "any", topic_text: null })} />
                </>
              ) : (
                <>
                  <input
                    autoFocus
                    value={ownTopic}
                    maxLength={60}
                    onChange={(event) => setOwnTopic(event.target.value)}
                    placeholder={T.recommend.ownTopicPlaceholder}
                    className="glass h-14 w-full rounded-2xl px-4 text-[17px] outline-none focus:ring-2 focus:ring-[var(--accent)]"
                  />
                  <Button
                    className="w-full"
                    disabled={ownTopic.trim().length < 2}
                    onClick={() => answer({ topic: "any", topic_text: ownTopic.trim() })}
                  >
                    {T.recommend.next}
                  </Button>
                  <Button variant="ghost" className="w-full" onClick={() => setOwnTopic(null)}>
                    {T.recommend.back}
                  </Button>
                </>
              )}
            </Question>
          )}

          {step === 4 && (
            <Question title={T.recommend.questions.length}>
              {Object.entries(T.recommend.length).map(([value, label]) => (
                <Option key={value} label={label} onClick={() => answer({ length: value as Answers["length"] })} />
              ))}
              <Option label={`🤷 ${T.recommend.any}`} onClick={() => answer({ length: "any" })} />
            </Question>
          )}

          {step === 5 && !showResults && (
            <Question title={T.recommend.questions.mood}>
              {Object.entries(T.recommend.mood).map(([value, label]) => (
                <Option key={value} label={label} onClick={() => answer({ mood: value as Answers["mood"] })} />
              ))}
              <Option label={`🤷 ${T.recommend.any}`} onClick={() => answer({ mood: "any" })} />
            </Question>
          )}

          {showResults && loading && (
            <Card strong className="flex flex-col items-center gap-4 px-6 py-12 text-center">
              <Spinner className="size-8 text-accent" />
              <p className="text-[15px] font-semibold">{T.recommend.loading}</p>
            </Card>
          )}

          {showResults && result && (
            <>
              <h2 className="mb-3 px-1 text-[19px] font-bold tracking-tight">{T.recommend.results}</h2>
              {result.items.length === 0 ? (
                <Empty emoji="🧠" text={T.recommend.empty} />
              ) : (
                <div className="space-y-3">
                  {result.items.map((item, index) => (
                    <motion.div
                      key={item.book.id}
                      initial={{ opacity: 0, y: 12 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ delay: index * 0.06 }}
                    >
                      <Card onClick={() => navigate(`/book/${item.book.id}`)} className="flex gap-4 p-4">
                        <BookCover book={item.book} className="w-[64px]" />
                        <div className="min-w-0">
                          <div className="text-[16px] leading-snug font-bold">
                            {item.position}. {item.book.title}
                          </div>
                          <div className="truncate text-[13px] text-muted">{authorsLine(item.book.authors)}</div>
                          <p className="mt-2 text-[13.5px] leading-relaxed">{item.reason}</p>
                        </div>
                      </Card>
                    </motion.div>
                  ))}
                </div>
              )}
              <p className="mt-3 px-1 text-[12.5px] leading-relaxed text-muted">{note(result)}</p>
              <div className="mt-4 grid grid-cols-2 gap-2">
                <Button variant="glass" onClick={() => run(answers, true)} disabled={result.items.length === 0}>
                  {T.recommend.more}
                </Button>
                <Button variant="glass" onClick={restart}>
                  {T.recommend.restart}
                </Button>
              </div>
            </>
          )}
        </motion.div>
      </AnimatePresence>

      {step > 1 && !showResults && (
        <Button variant="ghost" className="mt-3 w-full" onClick={() => setStep(step - 1)}>
          {T.recommend.back}
        </Button>
      )}
    </Page>
  );
}

function Question({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div>
      <h2 className="mb-4 px-1 text-[21px] leading-snug font-bold tracking-tight">{title}</h2>
      <div className="space-y-2">{children}</div>
    </div>
  );
}
