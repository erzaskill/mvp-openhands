import React, { useState, useEffect } from 'react';

interface User {
  id: string;
  skautisPersonId: string;
  email: string;
  displayName: string;
  isAdmin: boolean;
}

interface EventItem {
  id: string;
  name: string;
  startDate: string;
  endDate: string;
  registrationOpensAt: string;
  registrationClosesAt: string;
  programSelectionOpensAt: string;
  programSelectionClosesAt: string;
  capacity: number | null;
  maxGroupSize: number | null;
  openRoles: string[];
  registeredCount: number;
  organizerUserIds?: string[];
}

interface MockPerson {
  personId: string;
  firstName: string;
  lastName: string;
  birthDate: string;
  email: string;
  unit: string;
  isAdmin?: boolean;
}

export default function App() {
  const [token, setToken] = useState<string | null>(localStorage.getItem('auth_token'));
  const [user, setUser] = useState<User | null>(null);
  const [mockPersons, setMockPersons] = useState<MockPerson[]>([]);
  const [events, setEvents] = useState<EventItem[]>([]);
  const [selectedEventId, setSelectedEventId] = useState<string | null>(null);
  const [eventDetail, setEventDetail] = useState<EventItem | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  const [newEvent, setNewEvent] = useState({
    name: '',
    startDate: '',
    endDate: '',
    registrationOpensAt: '',
    registrationClosesAt: '',
    programSelectionOpensAt: '',
    programSelectionClosesAt: '',
    capacity: '100',
    maxGroupSize: '15',
  });
  const [showCreateModal, setShowCreateModal] = useState(false);

  const API_BASE = '/api/v1';

  useEffect(() => {
    fetchMockPersons();
    if (token) {
      fetchMe();
    }
    fetchEvents();
  }, [token]);

  useEffect(() => {
    if (selectedEventId) {
      fetchEventDetail(selectedEventId);
    } else {
      setEventDetail(null);
    }
  }, [selectedEventId]);

  const fetchMockPersons = async () => {
    try {
      const res = await fetch(`${API_BASE}/auth/skautis-mock/persons`);
      const data = await res.json();
      if (data.items) {
        setMockPersons(data.items);
      }
    } catch (e) {
      console.error('Failed to fetch mock persons', e);
    }
  };

  const fetchMe = async () => {
    try {
      const res = await fetch(`${API_BASE}/auth/me`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) {
        const data = await res.json();
        setUser(data.user);
      } else {
        handleLogout();
      }
    } catch (e) {
      handleLogout();
    }
  };

  const fetchEvents = async () => {
    try {
      const res = await fetch(`${API_BASE}/events`);
      const data = await res.json();
      if (data.items) {
        setEvents(data.items);
      }
    } catch (e) {
      console.error('Failed to fetch events', e);
    }
  };

  const fetchEventDetail = async (id: string) => {
    try {
      const headers: Record<string, string> = {};
      if (token) headers['Authorization'] = `Bearer ${token}`;
      const res = await fetch(`${API_BASE}/events/${id}`, { headers });
      if (res.ok) {
        const data = await res.json();
        setEventDetail(data);
      }
    } catch (e) {
      console.error('Failed to fetch event detail', e);
    }
  };

  const handleLogin = async (personId: string) => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`${API_BASE}/auth/skautis-mock/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ personId }),
      });
      if (res.ok) {
        const data = await res.json();
        setToken(data.token);
        setUser(data.user);
        localStorage.setItem('auth_token', data.token);
        setSuccessMsg(`Úspěšně přihlášen jako ${data.user.displayName}`);
      } else {
        setError('Chyba při přihlášení.');
      }
    } catch (e) {
      setError('Síťová chyba při přihlášení.');
    } finally {
      setLoading(false);
    }
  };

  const handleLogout = async () => {
    if (token) {
      try {
        await fetch(`${API_BASE}/auth/logout`, {
          method: 'POST',
          headers: { Authorization: `Bearer ${token}` },
        });
      } catch (e) {}
    }
    setToken(null);
    setUser(null);
    localStorage.removeItem('auth_token');
    setSuccessMsg('Byli jste odhlášeni.');
  };

  const handleCreateEvent = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!user || !user.isAdmin) return;
    setError(null);
    setSuccessMsg(null);

    try {
      const payload = {
        name: newEvent.name,
        startDate: newEvent.startDate,
        endDate: newEvent.endDate,
        registrationOpensAt: newEvent.registrationOpensAt ? new Date(newEvent.registrationOpensAt).toISOString() : new Date().toISOString(),
        registrationClosesAt: newEvent.registrationClosesAt ? new Date(newEvent.registrationClosesAt).toISOString() : new Date().toISOString(),
        programSelectionOpensAt: newEvent.programSelectionOpensAt ? new Date(newEvent.programSelectionOpensAt).toISOString() : new Date().toISOString(),
        programSelectionClosesAt: newEvent.programSelectionClosesAt ? new Date(newEvent.programSelectionClosesAt).toISOString() : new Date().toISOString(),
        capacity: newEvent.capacity ? parseInt(newEvent.capacity, 10) : null,
        maxGroupSize: newEvent.maxGroupSize ? parseInt(newEvent.maxGroupSize, 10) : null,
        openRoles: ['participant', 'group_leader'],
        organizerUserIds: [user.id],
      };

      const res = await fetch(`${API_BASE}/events`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify(payload),
      });

      if (res.ok) {
        setSuccessMsg('Akce byla úspěšně založena.');
        setShowCreateModal(false);
        fetchEvents();
      } else {
        const errData = await res.json();
        setError(errData.detail || 'Chyba při zakládání akce.');
      }
    } catch (e) {
      setError('Síťová chyba.');
    }
  };

  return (
    <div className="min-h-screen flex flex-col bg-slate-50 text-slate-900">
      <header className="bg-emerald-800 text-white shadow-md">
        <div className="max-w-6xl mx-auto px-4 py-4 flex flex-col sm:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-2 cursor-pointer" onClick={() => { setSelectedEventId(null); }}>
            <span className="text-2xl font-bold">⚜️</span>
            <h1 className="text-lg font-semibold">Registrační systém akcí – Junák</h1>
          </div>
          <div className="flex items-center gap-4 text-sm">
            {user ? (
              <div className="flex items-center gap-3">
                <span className="bg-emerald-700 px-3 py-1 rounded-full font-medium">
                  {user.displayName} {user.isAdmin && '(Admin)'}
                </span>
                <button
                  onClick={handleLogout}
                  className="bg-emerald-900 hover:bg-emerald-950 text-white px-3 py-1.5 rounded transition font-medium"
                >
                  Odhlásit se
                </button>
              </div>
            ) : (
              <span className="opacity-90">Nepřihlášen (Simulace SkautIS)</span>
            )}
          </div>
        </div>
      </header>

      <main className="flex-1 max-w-6xl w-full mx-auto px-4 py-8">
        {successMsg && (
          <div className="mb-4 p-4 bg-emerald-50 border border-emerald-200 text-emerald-800 rounded-lg text-sm">
            {successMsg}
          </div>
        )}
        {error && (
          <div className="mb-4 p-4 bg-rose-50 border border-rose-200 text-rose-800 rounded-lg text-sm">
            {error}
          </div>
        )}

        {!user ? (
          <section className="bg-white rounded-xl border border-slate-200 p-6 md:p-8 shadow-sm max-w-2xl mx-auto">
            <h2 className="text-2xl font-bold mb-4 text-slate-800">Přihlášení přes SkautIS (simulace)</h2>
            <p className="text-slate-600 mb-6 text-sm">
              Vyberte testovací osobu ze seznamu pro přihlášení do systému (US-F1.1). Žádné reálné heslo se nezadává.
            </p>
            <div className="space-y-3">
              {mockPersons.map((p) => (
                <div
                  key={p.personId}
                  className="flex items-center justify-between p-4 rounded-lg border border-slate-200 hover:border-emerald-500 hover:bg-emerald-50/30 transition"
                >
                  <div>
                    <div className="font-semibold text-slate-800">
                      {p.firstName} {p.lastName} {p.isAdmin && <span className="text-xs bg-amber-100 text-amber-800 px-2 py-0.5 rounded ml-2">Admin</span>}
                    </div>
                    <div className="text-xs text-slate-500">{p.unit} • {p.email} • Nar. {p.birthDate}</div>
                  </div>
                  <button
                    onClick={() => handleLogin(p.personId)}
                    disabled={loading}
                    className="bg-emerald-700 hover:bg-emerald-800 text-white px-4 py-2 rounded-lg text-sm font-medium transition shadow-sm"
                  >
                    Přihlásit
                  </button>
                </div>
              ))}
            </div>
          </section>
        ) : (
          <div className="space-y-6">
            <div className="flex items-center justify-between">
              <h2 className="text-2xl font-bold text-slate-800">Seznam akcí</h2>
              {user.isAdmin && (
                <button
                  onClick={() => setShowCreateModal(true)}
                  className="bg-emerald-700 hover:bg-emerald-800 text-white px-4 py-2 rounded-lg text-sm font-medium transition shadow-sm"
                >
                  + Založit novou akci (Admin)
                </button>
              )}
            </div>

            {selectedEventId && eventDetail ? (
              <div className="bg-white rounded-xl border border-slate-200 p-6 md:p-8 shadow-sm">
                <button
                  onClick={() => setSelectedEventId(null)}
                  className="text-emerald-700 hover:underline text-sm font-medium mb-4 inline-block"
                >
                  ← Zpět na seznam akcí
                </button>
                <h3 className="text-2xl font-bold text-slate-800 mb-2">{eventDetail.name}</h3>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm text-slate-600 mb-6">
                  <div>
                    <span className="font-semibold text-slate-700">Termín konání:</span> {eventDetail.startDate} až {eventDetail.endDate}
                  </div>
                  <div>
                    <span className="font-semibold text-slate-700">Registrace otevřena:</span> {new Date(eventDetail.registrationOpensAt).toLocaleString('cs-CZ')}
                  </div>
                  <div>
                    <span className="font-semibold text-slate-700">Kapacita:</span> {eventDetail.capacity ? `${eventDetail.registeredCount} / ${eventDetail.capacity} přihlášeno` : 'Neomezeno'}
                  </div>
                  <div>
                    <span className="font-semibold text-slate-700">Max. velikost skupiny:</span> {eventDetail.maxGroupSize || 'Neomezeno'}
                  </div>
                </div>
                <div className="p-4 bg-slate-50 rounded-lg border border-slate-200 text-sm text-slate-700">
                  <p className="font-semibold mb-1">Informace k řezu SLICE-1:</p>
                  <p>Infrastruktura, autentizace a správa akcí jsou aktivní. Registrace na tuto akci (SLICE-2) budou následovat v dalším řezu.</p>
                </div>
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                {events.map((ev) => (
                  <div
                    key={ev.id}
                    onClick={() => setSelectedEventId(ev.id)}
                    className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm hover:shadow-md hover:border-emerald-500 transition cursor-pointer flex flex-col justify-between"
                  >
                    <div>
                      <h3 className="text-lg font-bold text-slate-800 mb-2">{ev.name}</h3>
                      <p className="text-xs text-slate-500 mb-4">📅 {ev.startDate} – {ev.endDate}</p>
                      <div className="text-sm text-slate-600 space-y-1">
                        <div>Kapacita: {ev.capacity ? `${ev.registeredCount} / ${ev.capacity}` : 'Neomezeno'}</div>
                      </div>
                    </div>
                    <div className="mt-6 pt-4 border-t border-slate-100 flex items-center justify-between text-xs text-emerald-700 font-semibold">
                      <span>Detail akce →</span>
                    </div>
                  </div>
                ))}
              </div>
            )}

            {showCreateModal && (
              <div className="fixed inset-0 bg-slate-900/50 flex items-center justify-center p-4 z-50">
                <div className="bg-white rounded-xl max-w-lg w-full p-6 shadow-xl max-h-[90vh] overflow-y-auto">
                  <h3 className="text-xl font-bold mb-4 text-slate-800">Založení nové akce (US-F8.1)</h3>
                  <form onSubmit={handleCreateEvent} className="space-y-4">
                    <div>
                      <label className="block text-sm font-medium text-slate-700 mb-1">Název akce</label>
                      <input
                        type="text"
                        required
                        value={newEvent.name}
                        onChange={(e) => setNewEvent({ ...newEvent, name: e.target.value })}
                        className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-emerald-500 focus:outline-none"
                      />
                    </div>
                    <div className="grid grid-cols-2 gap-4">
                      <div>
                        <label className="block text-sm font-medium text-slate-700 mb-1">Datum začátku</label>
                        <input
                          type="date"
                          required
                          value={newEvent.startDate}
                          onChange={(e) => setNewEvent({ ...newEvent, startDate: e.target.value })}
                          className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-emerald-500 focus:outline-none"
                        />
                      </div>
                      <div>
                        <label className="block text-sm font-medium text-slate-700 mb-1">Datum konce</label>
                        <input
                          type="date"
                          required
                          value={newEvent.endDate}
                          onChange={(e) => setNewEvent({ ...newEvent, endDate: e.target.value })}
                          className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-emerald-500 focus:outline-none"
                        />
                      </div>
                    </div>
                    <div className="grid grid-cols-2 gap-4">
                      <div>
                        <label className="block text-sm font-medium text-slate-700 mb-1">Registrace od</label>
                        <input
                          type="datetime-local"
                          required
                          value={newEvent.registrationOpensAt}
                          onChange={(e) => setNewEvent({ ...newEvent, registrationOpensAt: e.target.value })}
                          className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-emerald-500 focus:outline-none"
                        />
                      </div>
                      <div>
                        <label className="block text-sm font-medium text-slate-700 mb-1">Registrace do</label>
                        <input
                          type="datetime-local"
                          required
                          value={newEvent.registrationClosesAt}
                          onChange={(e) => setNewEvent({ ...newEvent, registrationClosesAt: e.target.value })}
                          className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-emerald-500 focus:outline-none"
                        />
                      </div>
                    </div>
                    <div className="grid grid-cols-2 gap-4">
                      <div>
                        <label className="block text-sm font-medium text-slate-700 mb-1">Výběr programů od</label>
                        <input
                          type="datetime-local"
                          required
                          value={newEvent.programSelectionOpensAt}
                          onChange={(e) => setNewEvent({ ...newEvent, programSelectionOpensAt: e.target.value })}
                          className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-emerald-500 focus:outline-none"
                        />
                      </div>
                      <div>
                        <label className="block text-sm font-medium text-slate-700 mb-1">Výběr programů do</label>
                        <input
                          type="datetime-local"
                          required
                          value={newEvent.programSelectionClosesAt}
                          onChange={(e) => setNewEvent({ ...newEvent, programSelectionClosesAt: e.target.value })}
                          className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-emerald-500 focus:outline-none"
                        />
                      </div>
                    </div>
                    <div className="grid grid-cols-2 gap-4">
                      <div>
                        <label className="block text-sm font-medium text-slate-700 mb-1">Kapacita</label>
                        <input
                          type="number"
                          value={newEvent.capacity}
                          onChange={(e) => setNewEvent({ ...newEvent, capacity: e.target.value })}
                          className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-emerald-500 focus:outline-none"
                        />
                      </div>
                      <div>
                        <label className="block text-sm font-medium text-slate-700 mb-1">Max. velikost skupiny</label>
                        <input
                          type="number"
                          value={newEvent.maxGroupSize}
                          onChange={(e) => setNewEvent({ ...newEvent, maxGroupSize: e.target.value })}
                          className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-emerald-500 focus:outline-none"
                        />
                      </div>
                    </div>
                    <div className="flex justify-end gap-3 pt-4 border-t border-slate-100">
                      <button
                        type="button"
                        onClick={() => setShowCreateModal(false)}
                        className="px-4 py-2 text-sm text-slate-600 hover:bg-slate-100 rounded-lg transition"
                      >
                        Zrušit
                      </button>
                      <button
                        type="submit"
                        className="px-4 py-2 text-sm bg-emerald-700 hover:bg-emerald-800 text-white rounded-lg transition font-medium"
                      >
                        Založit akci
                      </button>
                    </div>
                  </form>
                </div>
              </div>
            )}
          </div>
        )}
      </main>
    </div>
  );
}
