import { Route, Routes } from "react-router-dom";
import { RequireRole } from "./auth";
import { AdminLayout, SiteLayout } from "./components/Layout";
import ApartmentPage from "./pages/ApartmentPage";
import Home from "./pages/Home";
import { Login, Register } from "./pages/Auth";
import MyBookings from "./pages/MyBookings";
import Dashboard from "./pages/admin/Dashboard";
import AdminBookings from "./pages/admin/Bookings";
import AdminApartments from "./pages/admin/Apartments";
import ApartmentForm from "./pages/admin/ApartmentForm";
import Tasks from "./pages/admin/Tasks";
import Expenses from "./pages/admin/Expenses";
import Staff from "./pages/admin/Staff";
import Places from "./pages/admin/Places";
import Statement from "./pages/owner/Statement";

export default function App() {
  return (
    <Routes>
      <Route element={<SiteLayout />}>
        <Route path="/" element={<Home />} />
        <Route path="/apartments/:id" element={<ApartmentPage />} />
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />
        <Route path="/my-bookings" element={<RequireRole roles={["guest"]}><MyBookings /></RequireRole>} />
      </Route>
      <Route path="/admin" element={<RequireRole roles={["admin"]}><AdminLayout /></RequireRole>}>
        <Route index element={<Dashboard />} />
        <Route path="bookings" element={<AdminBookings />} />
        <Route path="apartments" element={<AdminApartments />} />
        <Route path="apartments/:id" element={<ApartmentForm />} />
        <Route path="tasks" element={<Tasks />} />
        <Route path="expenses" element={<Expenses />} />
        <Route path="staff" element={<Staff />} />
        <Route path="places" element={<Places />} />
      </Route>
      <Route path="/owner" element={<RequireRole roles={["owner"]}><AdminLayout owner /></RequireRole>}>
        <Route index element={<Statement />} />
      </Route>
    </Routes>
  );
}
