import { Component, type ErrorInfo, type ReactNode } from "react";

interface Props {
  children: ReactNode;
}
interface State {
  hasError: boolean;
  message: string;
}

export class ErrorBoundary extends Component<Props, State> {
  state: State = { hasError: false, message: "" };

  static getDerivedStateFromError(error: Error): State {
    return { hasError: true, message: error.message };
  }

  componentDidCatch(error: Error, info: ErrorInfo): void {
    console.error("ULTRON UI ErrorBoundary:", error, info);
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="min-h-screen bg-[#08090C] text-[#F4F5F8] flex items-center justify-center p-6">
          <div className="glass-panel-accent rounded-2xl max-w-md w-full p-6 space-y-3">
            <h1 className="text-lg font-semibold text-[#FF5268]">Interface Recovery Mode</h1>
            <p className="text-sm text-[#8B93A5]">{this.state.message || "Unexpected rendering error."}</p>
            <button
              type="button"
              onClick={() => window.location.reload()}
              className="px-4 py-2 rounded-lg bg-[#FF263F] text-white text-sm font-medium"
            >
              Reload ULTRON AI
            </button>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}
