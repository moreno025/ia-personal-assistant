import { useEffect, useEffectEvent, useReducer, useRef } from "react";

import {
  type ChangeResult,
  EMPTY_AGENDA,
  reduceAgenda,
} from "@/lib/agenda/agenda";
import { type Change, loadAgenda, sendChange } from "@/lib/agenda/client";

/** The tasks of the day on screen, and how to change them. */
export function useAgenda() {
  const [state, dispatch] = useReducer(reduceAgenda, EMPTY_AGENDA);
  const lastLoad = useRef(0);
  // An answer can arrive after the user has chosen another day.
  const day = useRef(state.day);

  useEffect(() => {
    day.current = state.day;
  }, [state.day]);

  function load(chosen: string | null) {
    lastLoad.current += 1;
    return loadAgenda(chosen, lastLoad.current, dispatch);
  }

  const reload = () => load(day.current);
  const onReturn = useEffectEvent(() => void reload());

  useEffect(() => {
    onReturn();
    const whenVisible = () => {
      if (document.visibilityState === "visible") onReturn();
    };
    document.addEventListener("visibilitychange", whenVisible);
    return () => document.removeEventListener("visibilitychange", whenVisible);
  }, []);

  function showDay(chosen: string) {
    dispatch({ type: "show-day", day: chosen });
    void load(chosen === state.today ? null : chosen);
  }

  async function change(request: Change, inForm = false): Promise<ChangeResult> {
    const id = "id" in request ? request.id : null;
    dispatch({ type: "change", id });
    const result = await sendChange(request);
    dispatch({ type: "changed", result, inForm });
    const finish = () => dispatch({ type: "settled", id });
    if (result === "expired") finish();
    else void reload().then(finish);
    return result;
  }

  return { state, reload, showDay, change };
}

export type AgendaControls = ReturnType<typeof useAgenda>;
