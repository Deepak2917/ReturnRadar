import { BrowserRouter, Route, Routes } from "react-router-dom";
import { PreferencesProvider } from "./hooks/usePreferences";
import { AppLayout } from "./layouts/AppLayout";
import { AddPurchasePage } from "./pages/AddPurchasePage";
import { AskPage } from "./pages/AskPage";
import { ComparePage } from "./pages/ComparePage";
import { DashboardPage } from "./pages/DashboardPage";
import { EvaluationPage } from "./pages/EvaluationPage";
import { PoliciesPage } from "./pages/PoliciesPage";
import { PurchasesPage } from "./pages/PurchasesPage";
import { RemindersPage } from "./pages/RemindersPage";
import { WarrantiesPage } from "./pages/WarrantiesPage";

export function App() {
  return (
    <PreferencesProvider>
      <BrowserRouter>
        <AppLayout>
          <Routes>
            <Route path="/" element={<DashboardPage />} />
            <Route path="/ask" element={<AskPage />} />
            <Route path="/purchases" element={<PurchasesPage />} />
            <Route path="/add" element={<AddPurchasePage />} />
            <Route path="/policies" element={<PoliciesPage />} />
            <Route path="/compare" element={<ComparePage />} />
            <Route path="/warranties" element={<WarrantiesPage />} />
            <Route path="/reminders" element={<RemindersPage />} />
            <Route path="/evaluation" element={<EvaluationPage />} />
          </Routes>
        </AppLayout>
      </BrowserRouter>
    </PreferencesProvider>
  );
}

export default App;
