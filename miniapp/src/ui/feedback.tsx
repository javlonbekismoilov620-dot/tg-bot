/** Holat ekranlari, pastki varaq (sheet) va mukofot xabarlari. */
import { AnimatePresence, motion } from "framer-motion";
import { useEffect, type ReactNode } from "react";

import { dismiss, useNotices } from "../lib/notices";
import { T } from "../texts";
import { Button, Card, cx } from "./primitives";

export function Centered({
  emoji,
  title,
  text,
  action,
}: {
  emoji: string;
  title: string;
  text?: string;
  action?: ReactNode;
}) {
  return (
    <div className="flex min-h-[60vh] flex-col items-center justify-center px-8 text-center">
      <div className="text-[52px]" aria-hidden="true">
        {emoji}
      </div>
      <h1 className="mt-4 text-[20px] font-bold tracking-tight">{title}</h1>
      {text && <p className="mt-2 text-[15px] leading-relaxed text-muted">{text}</p>}
      {action && <div className="mt-6">{action}</div>}
    </div>
  );
}

export function ErrorState({ onRetry }: { onRetry?: () => void }) {
  return (
    <Centered
      emoji="📡"
      title={T.errorTitle}
      text={T.errorText}
      action={onRetry && <Button onClick={onRetry}>{T.retry}</Button>}
    />
  );
}

export function Empty({ emoji, text, action }: { emoji: string; text: string; action?: ReactNode }) {
  return (
    <Card className="px-6 py-8 text-center">
      <div className="text-[34px]" aria-hidden="true">
        {emoji}
      </div>
      <p className="mt-2 text-[14px] leading-relaxed text-muted">{text}</p>
      {action && <div className="mt-4">{action}</div>}
    </Card>
  );
}

export function Sheet({
  open,
  onClose,
  title,
  children,
}: {
  open: boolean;
  onClose: () => void;
  title: string;
  children: ReactNode;
}) {
  useEffect(() => {
    if (!open) return;
    const onKey = (event: KeyboardEvent) => event.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  return (
    <AnimatePresence>
      {open && (
        <div className="fixed inset-0 z-50" role="dialog" aria-modal="true" aria-label={title}>
          <motion.div
            className="absolute inset-0 bg-black/35"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={onClose}
          />
          <motion.div
            className="glass-strong absolute inset-x-0 bottom-0 max-h-[85vh] overflow-y-auto rounded-t-[30px] px-5 pt-3"
            style={{ paddingBottom: "calc(var(--safe-bottom) + 20px)" }}
            initial={{ y: "100%" }}
            animate={{ y: 0 }}
            exit={{ y: "100%" }}
            transition={{ type: "spring", stiffness: 420, damping: 40 }}
            drag="y"
            dragConstraints={{ top: 0, bottom: 0 }}
            dragElastic={{ top: 0, bottom: 0.6 }}
            onDragEnd={(_, info) => info.offset.y > 90 && onClose()}
          >
            <div className="mx-auto mb-3 h-1.5 w-10 rounded-full bg-hairline" />
            <h2 className="mb-4 text-[18px] font-bold tracking-tight">{title}</h2>
            {children}
          </motion.div>
        </div>
      )}
    </AnimatePresence>
  );
}

export function Toasts() {
  const notices = useNotices();
  return (
    <div
      className="pointer-events-none fixed inset-x-0 top-0 z-[60] flex flex-col items-center gap-2 px-4"
      style={{ paddingTop: "calc(var(--safe-top) + 12px)" }}
      aria-live="polite"
    >
      <AnimatePresence>
        {notices.map((notice) => (
          <motion.button
            key={notice.id}
            type="button"
            layout
            initial={{ opacity: 0, y: -24, scale: 0.96 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: -16, scale: 0.96 }}
            transition={{ type: "spring", stiffness: 500, damping: 34 }}
            onClick={() => dismiss(notice.id)}
            className={cx(
              "glass-strong pointer-events-auto w-full max-w-md rounded-2xl px-4 py-3 text-left text-[14px] leading-snug font-medium",
              notice.tone === "error" && "text-danger",
            )}
          >
            {notice.text}
          </motion.button>
        ))}
      </AnimatePresence>
    </div>
  );
}
