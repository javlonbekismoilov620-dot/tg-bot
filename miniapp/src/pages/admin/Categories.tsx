import { useState } from "react";

import { useAdminCategories, useSaveCategory } from "../../api/admin";
import type { AdminCategory } from "../../api/types";
import { push } from "../../lib/notices";
import { ErrorState } from "../../ui/feedback";
import { Page } from "../../ui/layout";
import { Button, Card, SectionTitle, Skeleton } from "../../ui/primitives";
import { Field, Input, Switch } from "./form";
import { A, errorText } from "./texts";

function CategoryRow({ category }: { category: AdminCategory }) {
  const save = useSaveCategory();
  const [name, setName] = useState(category.name);
  const [emoji, setEmoji] = useState(category.emoji);
  const changed = name !== category.name || emoji !== category.emoji;
  const submit = (patch: Partial<AdminCategory> = {}) =>
    save.mutate(
      { id: category.id, name: name.trim(), emoji, sort_order: category.sort_order, is_active: category.is_active, ...patch },
      { onSuccess: () => push(A.saved), onError: (error) => push(errorText(error), "error") },
    );
  return (
    <div className="space-y-2 py-3">
      <div className="flex gap-2">
        <Input value={emoji} onChange={(e) => setEmoji(e.target.value)} maxLength={16} className="w-16 text-center" aria-label={A.categories.emoji} />
        <Input value={name} onChange={(e) => setName(e.target.value)} maxLength={128} aria-label={A.categories.name} />
        {changed && (
          <Button size="sm" onClick={() => submit()} loading={save.isPending}>
            {A.save}
          </Button>
        )}
      </div>
      <Switch label={A.categories.active} checked={category.is_active} onChange={(is_active) => submit({ is_active })} />
    </div>
  );
}

export function CategoriesPage() {
  const categories = useAdminCategories();
  const save = useSaveCategory();
  const [name, setName] = useState("");
  const [emoji, setEmoji] = useState("");

  return (
    <Page title={A.sections.categories}>
      {categories.isPending ? (
        <Skeleton className="h-64" />
      ) : categories.isError ? (
        <ErrorState onRetry={() => categories.refetch()} />
      ) : (
        <Card className="divide-y divide-[var(--hairline)] px-4">
          {categories.data.map((category) => (
            <CategoryRow key={category.id} category={category} />
          ))}
        </Card>
      )}
      <SectionTitle>{A.categories.new}</SectionTitle>
      <Card className="space-y-3 p-4">
        <div className="flex gap-2">
          <div className="w-20">
            <Field label={A.categories.emoji}>
              <Input value={emoji} onChange={(e) => setEmoji(e.target.value)} maxLength={16} className="text-center" />
            </Field>
          </div>
          <div className="flex-1">
            <Field label={A.categories.name}>
              <Input value={name} onChange={(e) => setName(e.target.value)} maxLength={128} />
            </Field>
          </div>
        </div>
        <Button
          className="w-full"
          disabled={name.trim().length < 2}
          loading={save.isPending}
          onClick={() =>
            save.mutate(
              { name: name.trim(), emoji, sort_order: (categories.data?.length ?? 0) * 10, is_active: true },
              {
                onSuccess: () => {
                  push(A.saved);
                  setName("");
                  setEmoji("");
                },
                onError: (error) => push(errorText(error), "error"),
              },
            )
          }
        >
          {A.create}
        </Button>
      </Card>
    </Page>
  );
}
