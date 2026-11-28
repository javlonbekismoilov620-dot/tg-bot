import { useNavigate, useParams } from "react-router-dom";

import { ApiError } from "../api/client";
import { useAuthor } from "../api/hooks";
import { T } from "../texts";
import { BookRow } from "../ui/books";
import { Centered, ErrorState } from "../ui/feedback";
import { Page } from "../ui/layout";
import { Card, SectionTitle, Skeleton } from "../ui/primitives";

export function AuthorPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const author = useAuthor(Number(id));

  if (author.isPending) {
    return (
      <Page>
        <Skeleton className="h-9 w-2/3" />
        <Skeleton className="mt-4 h-32" />
      </Page>
    );
  }
  if (author.isError) {
    if (author.error instanceof ApiError && author.error.status === 404) {
      return <Centered emoji="✍️" title={T.notFound} />;
    }
    return <ErrorState onRetry={() => author.refetch()} />;
  }
  const data = author.data;
  return (
    <Page title={data.name} subtitle={data.years ?? undefined}>
      {data.bio && (
        <Card className="p-4">
          <p className="text-[15px] leading-relaxed whitespace-pre-line">{data.bio}</p>
        </Card>
      )}
      <SectionTitle>{T.library.books(String(data.books.length))}</SectionTitle>
      <Card className="p-1.5">
        {data.books.map((book) => (
          <BookRow key={book.id} book={book} onClick={() => navigate(`/book/${book.id}`)} />
        ))}
      </Card>
    </Page>
  );
}
