import React from "react";
import "@/App.css";
import { useAuth } from "@/contexts/AuthContext";
import LoginPage from "@/components/auth/LoginPage";
import MainApp from "@/MainApp";
import { Loader2 } from "lucide-react";

function App() {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="loading-container">
        <Loader2 className="animate-spin" size={48} />
        <p>Loading...</p>
      </div>
    );
  }

  return user ? <MainApp /> : <LoginPage />;
}

export default App;
