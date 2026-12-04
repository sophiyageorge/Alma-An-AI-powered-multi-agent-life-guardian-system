import { useCallback, useEffect, useRef, useState } from "react";
import { cacheResponse, readCached, runDeduped } from "../services/requestCache";

export function useAsyncData(load, requestKey) {
  const [data, setData] = useState(() => readCached(requestKey));
  const [error, setError] = useState(null);
  const [status, setStatus] = useState(() => readCached(requestKey) ? "success" : "idle");
  const [isRefreshing, setIsRefreshing] = useState(false);

  const loadRef = useRef(load);
  const dataRef = useRef(data);

  useEffect(() => {
    loadRef.current = load;
  }, [load]);

  useEffect(() => {
    dataRef.current = data;
  }, [data]);

  const reload = useCallback(async () => {
    const cached = readCached(requestKey);
    const availableData = cached || dataRef.current;
    if (cached && !dataRef.current) setData(cached);
    setStatus(availableData ? "success" : "loading");
    setIsRefreshing(Boolean(availableData));
    setError(null);
    try {
      const response = await runDeduped(requestKey, () => loadRef.current());
      cacheResponse(requestKey, response);
      setData(response);
      setStatus("success");
    } catch (requestError) {
      setError(requestError.message || "Unable to load data.");
      setStatus(availableData ? "success" : "error");
    } finally {
      setIsRefreshing(false);
    }
  }, [requestKey]);

  useEffect(() => {
    reload();
  }, [requestKey, reload]);

  return { data, error, status, loading: status === "loading", isRefreshing, reload };
}
