import React from "react";

interface State {
  hasError: boolean;
  errorMessage: string;
}

/**
 * ErrorBoundary global : empêche tout écran blanc en cas d'exception UI imprévue sur appareil modeste.
 */
export class ErrorBoundary extends React.Component<{ children: React.ReactNode }, State> {
  constructor(props: { children: React.ReactNode }) {
    super(props);
    this.state = { hasError: false, errorMessage: "" };
  }

  static getDerivedStateFromError(error: Error): State {
    return { hasError: true, errorMessage: error.message || "Erreur inattendue d'affichage." };
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="content-wrap">
          <div className="card">
            <h2>Incident d'affichage intercepté</h2>
            <div className="banner banner-error">{this.state.errorMessage}</div>
            <p className="muted">
              Vos saisies enregistrées hors ligne dans ce téléphone (IndexedDB) restent intactes.
            </p>
            <button type="button" className="btn btn-primary" onClick={() => window.location.reload()}>
              Recharger l'application
            </button>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}

