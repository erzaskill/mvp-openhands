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
  userId?: string;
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

  const [showCreateModal, setShowCreateModal] = useState(false);
  const [isEditing, setIsEditing] = useState(false);
  const [editingEventId, setEditingEventId] = useState<string | null>(null);

  const [eventForm, setEventForm] = useState({
    name: '',
    startDate: '',
    endDate: '',
    registrationOpensAt: '',
    registrationClosesAt: '',
    programSelectionOpensAt: '',
    programSelectionClosesAt: '',
    capacity: '100',
    maxGroupSize: '15',
    organizerUserIds: [] as string[],
  });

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

  const openCreateModal = () => {
    setIsEditing(false);
    setEditingEventId(null);
    setEventForm({
      name: '',
      startDate: '',
      endDate: '',
      registrationOpensAt: '',
      registrationClosesAt: '',
      programSelectionOpensAt: '',
      programSelectionClosesAt: '',
      capacity: '100',
      maxGroupSize: '15',
      organizerUserIds: user ? [user.id] : [],
    });
    setShowCreateModal(true);
  };

  const openEditModal = (ev: EventItem) => {
    setIsEditing(true);
    setEditingEventId(ev.id);
    setEventForm({
      name: ev.name,
      startDate: ev.startDate || '',
      endDate: ev.endDate || '',
      registrationOpensAt: ev.registrationOpensAt ? ev.registrationOpensAt.slice(0, 16) : '',
      registrationClosesAt: ev.registrationClosesAt ? ev.registrationClosesAt.slice(0, 16) : '',
      programSelectionOpensAt: ev.programSelectionOpensAt ? ev.programSelectionOpensAt.slice(0, 16) : '',
      programSelectionClosesAt: ev.programSelectionClosesAt ? ev.programSelectionClosesAt.slice(0, 16) : '',
      capacity: ev.capacity !== null ? String(ev.capacity) : '',
      maxGroupSize: ev.maxGroupSize !== null ? String(ev.maxGroupSize) : '',
      organizerUserIds: ev.organizerUserIds || [],
    });
    setShowCreateModal(true);
  };

  const handleSaveEvent = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!user) return;
    setError(null);
    setSuccessMsg(null);

    if (eventForm.organizerUserIds.length === 0) {
      setError('Musíte vybrat alespoň jednoho pořadatele.');
      return;
    }

    try {
      const payload = {
        name: eventForm.name,
        startDate: eventForm.startDate,
        endDate: eventForm.endDate,
        registrationOpensAt: eventForm.registrationOpensAt ? new Date(eventForm.registrationOpensAt).toISOString() : new Date().toISOString(),
        registrationClosesAt: eventForm.registrationClosesAt ? new Date(eventForm.registrationClosesAt).toISOString() : new Date().toISOString(),
        programSelectionOpensAt: eventForm.programSelectionOpensAt ? new Date(eventForm.programSelectionOpensAt).toISOString() : new Date().toISOString(),
        programSelectionClosesAt: eventForm.programSelectionClosesAt ? new Date(eventForm.programSelectionClosesAt).toISOString() : new Date().toISOString(),
        capacity: eventForm.capacity ? parseInt(eventForm.capacity, 10) : null,
        maxGroupSize: eventForm.maxGroupSize ? parseInt(eventForm.maxGroupSize, 10) : null,
        openRoles: ['participant', 'group_leader'],
        organizerUserIds: eventForm.organizerUserIds,
      };

      let res;
      if (isEditing && editingEventId) {
        res = await fetch(`${API_BASE}/events/${editingEventId}`, {
          method: 'PATCH',
          headers: {
            'Content-Type': 'application/json',
            Authorization: `Bearer ${token}`,
          },
          body: JSON.stringify(payload),
        });
      } else {
        res = await fetch(`${API_BASE}/events`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            Authorization: `Bearer ${token}`,
          },
          body: JSON.stringify(payload),
        });
      }

      if (res.ok) {
        setSuccessMsg(isEditing ? 'Akce byla úspěšně upravena.' : 'Akce byla úspěšně založena.');
        setShowCreateModal(false);
        fetchEvents();
        if (selectedEventId) {
          fetchEventDetail(selectedEventId);
        }
      } else {
        const errData = await res.json();
        setError(errData.detail || 'Chyba při ukládání akce.');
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
                  onClick={openCreateModal}
                  className="bg-emerald-700 hover:bg-emerald-800 text-white px-4 py-2 rounded-lg text-sm font-medium transition shadow-sm"
                >
                  + Založit novou akci (Admin)
                </button>
              )}
            </div>

            {selectedEventId && eventDetail ? (
              <div className="bg-white rounded-xl border border-slate-200 p-6 md:p-8 shadow-sm">
                <div className="flex items-center justify-between mb-4">
                  <button
                    onClick={() => setSelectedEventId(null)}
                    className="text-emerald-700 hover:underline text-sm font-medium inline-block"
                  >
                    ← Zpět na seznam akcí
                  </button>
                  {user.isAdmin && (
                    <button
                      onClick={() => openEditModal(eventDetail)}
                      className="bg-slate-800 hover:bg-slate-900 text-white px-4 py-1.5 rounded-lg text-xs font-medium transition"
                    >
                      Upravit akci / pořadatele (US-F8.1, F2.3)
                    </button>
                  )}
                </div>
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
                  {eventDetail.organizerUserIds && (
                    <div className="col-span-2">
                      <span className="font-semibold text-slate-700">ID pořadatelů (organizerUserIds UUID):</span> {eventDetail.organizerUserIds.join(', ')}
                    </div>
                  )}
                </div>
                <div className="p-4 bg-slate-50 rounded-lg border border-slate-200 text-sm text-slate-700">
                  <p className="font-semibold mb-1">Informace k řezu SLICE-1:</p>
                  <p>Infrastruktura, autentizace, správa akcí a výběr pořadatelů (UUID) jsou plně aktivní.</p>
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
                  <h3 className="text-xl font-bold mb-4 text-slate-800">
                    {isEditing ? 'Úprava akce & pořadatelů (US-F8.1)' : 'Založení nové akce & výběr pořadatelů (US-F8.1)'}
                  </h3>
                  <form onSubmit={handleSaveEvent} className="space-y-4">
                    <div>
                      <label className="block text-sm font-medium text-slate-700 mb-1">Název akce</label>
                      <input
                        type="text"
                        required
                        value={eventForm.name}
                        onChange={(e) => setEventForm({ ...eventForm, name: e.target.value })}
                        className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-emerald-500 focus:outline-none"
                      />
                    </div>
                    <div className="grid grid-cols-2 gap-4">
                      <div>
                        <label className="block text-sm font-medium text-slate-700 mb-1">Datum začátku</label>
                        <input
                          type="date"
                          required
                          value={eventForm.startDate}
                          onChange={(e) => setEventForm({ ...eventForm, startDate: e.target.value })}
                          className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-emerald-500 focus:outline-none"
                        />
                      </div>
                      <div>
                        <label className="block text-sm font-medium text-slate-700 mb-1">Datum konce</label>
                        <input
                          type="date"
                          required
                          value={eventForm.endDate}
                          onChange={(e) => setEventForm({ ...eventForm, endDate: e.target.value })}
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
                          value={eventForm.registrationOpensAt}
                          onChange={(e) => setEventForm({ ...eventForm, registrationOpensAt: e.target.value })}
                          className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-emerald-500 focus:outline-none"
                        />
                      </div>
                      <div>
                        <label className="block text-sm font-medium text-slate-700 mb-1">Registrace do</label>
                        <input
                          type="datetime-local"
                          required
                          value={eventForm.registrationClosesAt}
                          onChange={(e) => setEventForm({ ...eventForm, registrationClosesAt: e.target.value })}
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
                          value={eventForm.programSelectionOpensAt}
                          onChange={(e) => setEventForm({ ...eventForm, programSelectionOpensAt: e.target.value })}
                          className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-emerald-500 focus:outline-none"
                        />
                      </div>
                      <div>
                        <label className="block text-sm font-medium text-slate-700 mb-1">Výběr programů do</label>
                        <input
                          type="datetime-local"
                          required
                          value={eventForm.programSelectionClosesAt}
                          onChange={(e) => setEventForm({ ...eventForm, programSelectionClosesAt: e.target.value })}
                          className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-emerald-500 focus:outline-none"
                        />
                      </div>
                    </div>
                    <div className="grid grid-cols-2 gap-4">
                      <div>
                        <label className="block text-sm font-medium text-slate-700 mb-1">Kapacita (min. 1)</label>
                        <input
                          type="number"
                          min="1"
                          value={eventForm.capacity}
                          onChange={(e) => setEventForm({ ...eventForm, capacity: e.target.value })}
                          className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-emerald-500 focus:outline-none"
                        />
                      </div>
                      <div>
                        <label className="block text-sm font-medium text-slate-700 mb-1">Max. velikost skupiny</label>
                        <input
                          type="number"
                          min="1"
                          value={eventForm.maxGroupSize}
                          onChange={(e) => setEventForm({ ...eventForm, maxGroupSize: e.target.value })}
                          className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-emerald-500 focus:outline-none"
                        />
                      </div>
                    </div>

                    <div>
                      <label className="block text-sm font-medium text-slate-700 mb-2">Hlavní pořadatelé akce (US-F8.1 - min. 1, UUID)</label>
                      <div className="space-y-2 max-h-40 overflow-y-auto border border-slate-200 rounded-lg p-3 bg-slate-50">
                        {mockPersons.map((p) => {
                          const organizerId = p.userId || '';
                          const isSelected = organizerId ? eventForm.organizerUserIds.includes(organizerId) : false;
                          return (
                            <label key={p.personId} className="flex items-center gap-2 text-sm text-slate-700 cursor-pointer">
                              <input
                                type="checkbox"
                                checked={isSelected}
                                onChange={(e) => {
                                  const checked = e.target.checked;
                                  if (!organizerId) return;
                                  if (checked) {
                                    setEventForm({
                                      ...eventForm,
                                      organizerUserIds: [...eventForm.organizerUserIds, organizerId],
                                    });
                                  } else {
                                    setEventForm({
                                      ...eventForm,
                                      organizerUserIds: eventForm.organizerUserIds.filter((id) => id !== organizerId),
                                    });
                                  }
                                }}
                                className="rounded text-emerald-600 focus:ring-emerald-500"
                              />
                              <span>{p.firstName} {p.lastName} ({p.unit})</span>
                            </label>
                          );
                        })}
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
                        {isEditing ? 'Uložit změny' : 'Založit akci'}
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
