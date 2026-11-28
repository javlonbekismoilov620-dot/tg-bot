import { useState } from "react";

import { useAdminMeta, useCommunityActions, useQuizQuestions } from "../../api/admin";
import type { QuizForm } from "../../api/types";
import { push } from "../../lib/notices";
import { Page } from "../../ui/layout";
import { Button, Card, SectionTitle, cx } from "../../ui/primitives";
import { Field, Input, Pager, Select, Switch, TextArea, nullable } from "./form";
import { A, errorText } from "./texts";

const today = () => new Date().toISOString().slice(0, 10);

function ClubCard() {
  const { club } = useCommunityActions();
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [link, setLink] = useState("");
  return (
    <Card className="space-y-3 p-4">
      <Field label={A.community.clubName}>
        <Input value={name} onChange={(e) => setName(e.target.value)} maxLength={128} />
      </Field>
      <Field label={A.community.clubDescription}>
        <TextArea value={description} onChange={(e) => setDescription(e.target.value)} maxLength={1000} />
      </Field>
      <Field label={A.community.clubLink}>
        <Input value={link} onChange={(e) => setLink(e.target.value)} inputMode="url" placeholder="https://t.me/" />
      </Field>
      <Button
        className="w-full"
        disabled={name.trim().length < 3}
        loading={club.isPending}
        onClick={() =>
          club.mutate(
            { name: name.trim(), description: nullable(description), telegram_url: nullable(link) },
            {
              onSuccess: () => {
                push(A.saved);
                setName("");
                setDescription("");
                setLink("");
              },
              onError: (error) => push(errorText(error), "error"),
            },
          )
        }
      >
        {A.create}
      </Button>
    </Card>
  );
}

function MarathonCard() {
  const { marathon } = useCommunityActions();
  const [title, setTitle] = useState("");
  const [unit, setUnit] = useState<"pages" | "books">("pages");
  const [target, setTarget] = useState("500");
  const [starts, setStarts] = useState(today());
  const [ends, setEnds] = useState(today());
  const [reward, setReward] = useState("50");
  return (
    <Card className="space-y-3 p-4">
      <Field label={A.community.marathonTitle}>
        <Input value={title} onChange={(e) => setTitle(e.target.value)} maxLength={128} />
      </Field>
      <div className="grid grid-cols-2 gap-3">
        <Field label={A.community.unit}>
          <Select
            value={unit}
            onChange={(v) => setUnit(v as "pages" | "books")}
            options={Object.entries(A.community.units).map(([value, label]) => ({ value, label }))}
          />
        </Field>
        <Field label={A.community.target}>
          <Input inputMode="numeric" value={target} onChange={(e) => setTarget(e.target.value.replace(/\D/g, ""))} />
        </Field>
        <Field label={A.community.starts}>
          <Input type="date" value={starts} onChange={(e) => setStarts(e.target.value)} />
        </Field>
        <Field label={A.community.ends}>
          <Input type="date" value={ends} onChange={(e) => setEnds(e.target.value)} />
        </Field>
      </div>
      <Field label={A.community.reward}>
        <Input inputMode="numeric" value={reward} onChange={(e) => setReward(e.target.value.replace(/\D/g, ""))} />
      </Field>
      <Button
        className="w-full"
        disabled={title.trim().length < 3}
        loading={marathon.isPending}
        onClick={() =>
          marathon.mutate(
            {
              title: title.trim(),
              unit,
              target: Number(target),
              starts_on: starts,
              ends_on: ends,
              reward_coins: Number(reward || 0),
            },
            {
              onSuccess: () => {
                push(A.saved);
                setTitle("");
              },
              onError: (error) => push(errorText(error), "error"),
            },
          )
        }
      >
        {A.create}
      </Button>
    </Card>
  );
}

const EMPTY_QUIZ: QuizForm = { topic: "authors", question: "", options: ["", "", "", ""], correct_index: 0, explanation: null };

function QuizCard() {
  const meta = useAdminMeta();
  const { quiz, toggleQuiz } = useCommunityActions();
  const [form, setForm] = useState<QuizForm>(EMPTY_QUIZ);
  const [page, setPage] = useState(0);
  const questions = useQuizQuestions(page);
  const ready = form.question.trim().length >= 10 && form.options.every((o) => o.trim());

  return (
    <>
      <Card className="space-y-3 p-4">
        <Field label={A.community.topic}>
          <Select
            value={form.topic}
            onChange={(v) => setForm({ ...form, topic: v as QuizForm["topic"] })}
            options={(meta.data?.quiz_topics ?? []).map((t) => ({ value: t.code, label: t.name }))}
          />
        </Field>
        <Field label={A.community.question}>
          <TextArea value={form.question} onChange={(e) => setForm({ ...form, question: e.target.value })} maxLength={300} />
        </Field>
        {form.options.map((option, index) => (
          <div key={index} className="flex items-center gap-2">
            <button
              type="button"
              aria-label={A.community.correct}
              aria-pressed={form.correct_index === index}
              onClick={() => setForm({ ...form, correct_index: index })}
              className={cx(
                "flex size-9 shrink-0 items-center justify-center rounded-full text-[14px] font-bold",
                form.correct_index === index ? "bg-success text-white" : "bg-hairline text-muted",
              )}
            >
              {form.correct_index === index ? "✓" : index + 1}
            </button>
            <Input
              value={option}
              placeholder={A.community.option(index + 1)}
              maxLength={100}
              onChange={(e) => setForm({ ...form, options: form.options.map((o, i) => (i === index ? e.target.value : o)) })}
            />
          </div>
        ))}
        <Field label={A.community.explanation}>
          <Input
            value={form.explanation ?? ""}
            onChange={(e) => setForm({ ...form, explanation: e.target.value })}
            maxLength={500}
          />
        </Field>
        <Button
          className="w-full"
          disabled={!ready}
          loading={quiz.isPending}
          onClick={() =>
            quiz.mutate(
              { ...form, question: form.question.trim(), options: form.options.map((o) => o.trim()), explanation: nullable(form.explanation ?? "") },
              {
                onSuccess: () => {
                  push(A.saved);
                  setForm(EMPTY_QUIZ);
                },
                onError: (error) => push(errorText(error), "error"),
              },
            )
          }
        >
          {A.add}
        </Button>
      </Card>

      <SectionTitle>{A.community.questions}</SectionTitle>
      <Card className="divide-y divide-[var(--hairline)] px-4">
        {(questions.data?.items ?? []).map((question) => (
          <div key={question.id} className="py-2">
            <div className="text-[14px] leading-snug font-medium">{question.question}</div>
            <div className="text-[12px] text-muted">✓ {question.options[question.correct_index]}</div>
            <Switch
              label={A.community.active}
              checked={question.is_active}
              onChange={(active) => toggleQuiz.mutate({ id: question.id, active })}
            />
          </div>
        ))}
      </Card>
      {questions.data && <Pager page={questions.data.page} pages={questions.data.pages} onPage={setPage} />}
    </>
  );
}

export function CommunityPage() {
  return (
    <Page title={A.sections.community}>
      <SectionTitle>{A.community.club}</SectionTitle>
      <ClubCard />
      <SectionTitle>{A.community.marathon}</SectionTitle>
      <MarathonCard />
      <SectionTitle>{A.community.quiz}</SectionTitle>
      <QuizCard />
    </Page>
  );
}
