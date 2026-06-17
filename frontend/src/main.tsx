import { createRoot } from "react-dom/client";
import { setAuthTokenGetter } from "@/lib/api-client";
import App from "./App";
import "./index.css";

// Wire the JWT from localStorage into every generated API hook automatically
setAuthTokenGetter(() => localStorage.getItem("access_token"));

createRoot(document.getElementById("root")!).render(<App />);
