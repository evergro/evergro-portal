import { watch } from "vue"
import { usePromoFlow } from "./usePromoFlow"

// A step that loads the campaign's flow keeps the number of its questions for the progress bar of every step
export function useQuestionCount(flow: { data?: { questions: unknown[] } | null }) {
  const { state } = usePromoFlow()
  watch(
    () => flow.data,
    (data) => data && (state.questionCount = data.questions.length),
    { immediate: true },
  )
}
