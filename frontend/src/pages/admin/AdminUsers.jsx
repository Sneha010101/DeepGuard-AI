import { useEffect, useState } from "react";

import {
  Users,
  Search,
  RefreshCw,
  Eye,
  Pencil,
  ShieldBan,
  UserCheck,
  UserMinus,
  X
} from "lucide-react";

import {
  getUsers,
  getUser,
  updateUser,
  updateUserStatus,
  resetUserPassword
} from "../../services/adminService";

import { getErrorMessage } from "../../services/api";

export default function AdminUsers() {

  const [users, setUsers] = useState([]);
  const [search, setSearch] = useState("");
  const [query, setQuery] = useState("");
  const [status, setStatus] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  const [page, setPage] = useState(1);
  const [pages, setPages] = useState(1);
  const [total, setTotal] = useState(0);

  const [selected, setSelected] = useState(null);
  const [modal, setModal] = useState("");
  const [busy, setBusy] = useState(false);

  const [adminPassword, setAdminPassword] =
    useState("");

  const [temporaryPassword, setTemporaryPassword] =
    useState("");

  const [form, setForm] = useState({
    name: "",
    email: "",
    mobile: ""
  });

  const [refresh, setRefresh] = useState(0);

  useEffect(() => {

    let active = true;

    async function loadUsers() {

      setLoading(true);
      setError("");

      try {

        const result = await getUsers({
          search: query,
          status: status || undefined,
          page,
          per_page: 20
        });

        if (active) {

          const userList = result.users ?? result.items;

        if (!Array.isArray(userList)) {
            throw new Error("Unexpected user list response");
        }

          setUsers(userList);
          setPages(result.pages || 1);
          setTotal(result.total || 0);

        }

      } catch (err) {

        if (active) {
          setError(getErrorMessage(err));
        }

      } finally {

        if (active) setLoading(false);

      }
    }

    loadUsers();

    return () => {
      active = false;
    };

  }, [query, status, page, refresh]);


  function reload() {

    setRefresh(value => value + 1);

  }


  function closeModal() {

    if (busy) return;

    setModal("");
    setSelected(null);
    setAdminPassword("");
    setTemporaryPassword("");

  }


  async function openDetails(user) {

    setError("");
    setBusy(true);

    try {

      const result = await getUser(user.id);

      setSelected(result.user || result);
      setModal("details");

    } catch (err) {

      setError(getErrorMessage(err));

    } finally {

      setBusy(false);

    }
  }


  function openEdit(user) {

    setSelected(user);

    setForm({
      name: user.name || "",
      email: user.email || "",
      mobile: user.mobile || ""
    });

    setError("");
    setModal("edit");

  }


  async function saveUser(event) {

    event.preventDefault();

    setBusy(true);
    setError("");

    try {

      await updateUser(selected.id, form);

      setMessage("User updated successfully.");
      setModal("");
      setSelected(null);

      reload();

    } catch (err) {

      setError(getErrorMessage(err));

    } finally {

      setBusy(false);

    }
  }


  async function changeStatus(user, newStatus) {

    const confirmed = window.confirm(
      `Change ${user.name}'s account status to ${newStatus}?`
    );

    if (!confirmed) return;

    setBusy(true);
    setError("");
    setMessage("");

    try {

      await updateUserStatus(
        user.id,
        newStatus
      );

      setMessage(
        `Account status changed to ${newStatus}.`
      );

      reload();

    } catch (err) {

      setError(getErrorMessage(err));

    } finally {

      setBusy(false);

    }
  }


  function openReset(user) {

    setSelected(user);
    setAdminPassword("");
    setTemporaryPassword("");
    setError("");
    setModal("reset");

  }


  async function resetPassword(event) {

    event.preventDefault();

    setBusy(true);
    setError("");

    try {

      const result = await resetUserPassword(
        selected.id,
        adminPassword
      );

      if (!result?.temporary_password) {

        throw new Error(
          "Reset response did not contain a temporary password. Check the account before retrying."
        );

      }

      setTemporaryPassword(
        result.temporary_password
      );

      setMessage("Password reset successful.");

      reload();

    } catch (err) {

      setError(
        err.response
          ? getErrorMessage(err)
          : err.message
      );

    } finally {

      setAdminPassword("");
      setBusy(false);

    }
  }


  function formatDate(value) {

    if (!value) return "Never";

    const date = new Date(value);

    return Number.isNaN(date.getTime())
      ? "Unavailable"
      : date.toLocaleString();

  }


  return (

    <div className="dg-dashboard">

      <div className="dg-page-heading">

        <div>

          <span className="dg-eyebrow">
            USER ADMINISTRATION
          </span>

          <h1>Manage Users</h1>

          <p>
            View and manage registered accounts.
          </p>

        </div>

        <button
          className="dg-secondary-btn"
          onClick={reload}
          disabled={busy}
        >
          <RefreshCw size={17} />
          Refresh
        </button>

      </div>

      {error && !modal && (
        <div className="dg-error" role="alert">
          {error}
        </div>
      )}

      {message && (
        <div className="dg-success" role="status">
          {message}
        </div>
      )}

      <section className="dg-panel">

        <div className="dg-user-summary">

          <Users size={24} />

          <div>
            <small>Matching accounts</small>
            <h2>{total}</h2>
          </div>

        </div>

        <div className="dg-table-toolbar">

          <form
            className="dg-search-form"
            onSubmit={event => {
              event.preventDefault();
              setPage(1);
              setQuery(search.trim());
            }}
          >

            <div className="dg-input">

              <Search size={18} />

              <input
                placeholder="Search name or email..."
                aria-label="Search users"
                value={search}
                onChange={event =>
                  setSearch(event.target.value)
                }
              />

            </div>

            <button
              className="dg-secondary-btn"
              type="submit"
            >
              Search
            </button>

          </form>

          <select
            className="dg-field"
            aria-label="Filter account status"
            value={status}
            onChange={event => {
              setPage(1);
              setStatus(event.target.value);
            }}
          >

            <option value="">All Statuses</option>
            <option value="active">Active</option>
            <option value="blocked">Blocked</option>
            <option value="deactivated">
              Deactivated
            </option>

          </select>

        </div>

        {loading ? (

          <div className="dg-loading">
            <div className="dg-spinner" />
            Loading users...
          </div>

        ) : (

          <div className="dg-table-wrap">

            <table className="dg-table">

              <thead>

                <tr>
                  <th>ID</th>
                  <th>User</th>
                  <th>Mobile</th>
                  <th>Role</th>
                  <th>Status</th>
                  <th>Last Login</th>
                  <th>Actions</th>
                </tr>

              </thead>

              <tbody>

                {users.map(user => (

                  <tr key={user.id}>

                    <td>#{user.id}</td>

                    <td>
                      <strong>{user.name}</strong>
                      <small>{user.email}</small>
                    </td>

                    <td>{user.mobile || "—"}</td>

                    <td>{user.role}</td>

                    <td>

                      <span
                        className={
                          `dg-badge dg-badge-${user.status}`
                        }
                      >
                        {user.status}
                      </span>

                    </td>

                    <td>
                      {formatDate(user.last_login)}
                    </td>

                    <td>

                      <div className="dg-actions">

                        <button
                          title="View details"
                          aria-label="View details"
                          disabled={busy}
                          onClick={() =>
                            openDetails(user)
                          }
                        >
                          <Eye size={17} />
                        </button>

                        {user.role !== "admin" && (

                          <>

                            <button
                              title="Edit user"
                              aria-label="Edit user"
                              disabled={busy}
                              onClick={() =>
                                openEdit(user)
                              }
                            >
                              <Pencil size={17} />
                            </button>

                            {user.status === "active" ? (

                              <button
                                title="Block user"
                                aria-label="Block user"
                                disabled={busy}
                                onClick={() =>
                                  changeStatus(
                                    user,
                                    "blocked"
                                  )
                                }
                              >
                                <ShieldBan size={17} />
                              </button>

                            ) : (

                              <button
                                title="Activate user"
                                aria-label="Activate user"
                                disabled={busy}
                                onClick={() =>
                                  changeStatus(
                                    user,
                                    "active"
                                  )
                                }
                              >
                                <UserCheck size={17} />
                              </button>

                            )}

                            <button
                              title="Deactivate user"
                              aria-label="Deactivate user"
                              disabled={
                                busy ||
                                user.status === "deactivated"
                              }
                              onClick={() =>
                                changeStatus(
                                  user,
                                  "deactivated"
                                )
                              }
                            >
                              <UserMinus size={17} />
                            </button>
                          </>
                        )}

                      </div>

                    </td>

                  </tr>

                ))}

                {users.length === 0 && (

                  <tr>
                    <td colSpan={7}>
                      No matching users found.
                    </td>
                  </tr>

                )}

              </tbody>

            </table>

          </div>

        )}

        <div className="dg-pagination">

          <button
            className="dg-secondary-btn"
            disabled={page <= 1 || loading}
            onClick={() => setPage(p => p - 1)}
          >
            Previous
          </button>

          <span>Page {page} of {pages}</span>

          <button
            className="dg-secondary-btn"
            disabled={page >= pages || loading}
            onClick={() => setPage(p => p + 1)}
          >
            Next
          </button>

        </div>

      </section>

      {modal && selected && (

        <div className="dg-modal-overlay">

          <section
            className="dg-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="user-modal-title"
          >

            <div className="dg-modal-header">

              <h2 id="user-modal-title">

                {modal === "details"
                  ? "User Details"
                  : modal === "edit"
                  ? "Edit User"
                  : "Reset Password"}

              </h2>

              <button
                onClick={closeModal}
                disabled={busy}
                aria-label="Close dialog"
              >
                <X size={23} />
              </button>

            </div>

            {error && (
              <div className="dg-error">
                {error}
              </div>
            )}

            {modal === "details" && (

              <div className="dg-detail-list">

                {[
                  ["User ID", selected.id],
                  ["Name", selected.name],
                  ["Email", selected.email],
                  ["Mobile", selected.mobile || "—"],
                  ["Role", selected.role],
                  ["Status", selected.status],
                  ["Registered", formatDate(selected.created_at)],
                  ["Last Login", formatDate(selected.last_login)],
                  [
                    "Password Change Required",
                    selected.must_change_password
                      ? "Yes"
                      : "No"
                  ]
                ].map(([label, value]) => (

                  <div key={label}>
                    <span>{label}</span>
                    <strong>{value}</strong>
                  </div>

                ))}

              </div>

            )}

            {modal === "edit" && (

              <form
                className="dg-form"
                onSubmit={saveUser}
              >

                <label>
                  Full Name
                  <input
                    className="dg-field"
                    value={form.name}
                    minLength={2}
                    maxLength={100}
                    required
                    onChange={event =>
                      setForm({
                        ...form,
                        name: event.target.value
                      })
                    }
                  />
                </label>

                <label>
                  Email Address
                  <input
                    className="dg-field"
                    type="email"
                    value={form.email}
                    maxLength={254}
                    required
                    onChange={event =>
                      setForm({
                        ...form,
                        email: event.target.value
                      })
                    }
                  />
                </label>

                <label>
                  Mobile Number
                  <input
                    className="dg-field"
                    type="tel"
                    value={form.mobile}
                    maxLength={16}
                    onChange={event =>
                      setForm({
                        ...form,
                        mobile: event.target.value
                      })
                    }
                  />
                </label>

                <p>
                  Changing the email address will
                  revoke existing login sessions.
                </p>

                <button
                  className="dg-primary-btn"
                  disabled={busy}
                  type="submit"
                >
                  {busy ? "Saving..." : "Save Changes"}
                </button>

              </form>

            )}

            {modal === "reset" && (

              temporaryPassword ? (

                <div className="dg-form">

                  <div className="dg-success">
                    Temporary password generated.
                  </div>

                  <label>
                    Temporary Password
                    <input
                      className="dg-field"
                      value={temporaryPassword}
                      readOnly
                    />
                  </label>

                  <button
                    className="dg-secondary-btn"
                    onClick={async () => {
                      try {
                        await navigator.clipboard.writeText(
                          temporaryPassword
                        );
                        setMessage("Password copied.");
                      } catch {
                        setError("Unable to copy. Select the password manually.");
                      }
                    }}
                  >
                    Copy Password
                  </button>

                  <p>
                    Share this password securely with
                    the account owner. The user must
                    change it after signing in.
                  </p>

                  <button
                    className="dg-secondary-btn"
                    onClick={closeModal}
                  >
                    Close
                  </button>

                </div>

              ) : (

                <form
                  className="dg-form"
                  onSubmit={resetPassword}
                >

                  <p>
                    Reset password for {selected.email}.
                    Existing sessions will be revoked.
                  </p>

                  <label>
                    Confirm Administrator Password

                    <input
                      className="dg-field"
                      type="password"
                      autoComplete="current-password"
                      value={adminPassword}
                      required
                      onChange={event =>
                        setAdminPassword(
                          event.target.value
                        )
                      }
                    />

                  </label>

                  <button
                    className="dg-primary-btn"
                    type="submit"
                    disabled={busy}
                  >
                    {busy
                      ? "Resetting..."
                      : "Generate Temporary Password"}
                  </button>

                </form>

              )

            )}

          </section>

        </div>

      )}

    </div>

  );

}