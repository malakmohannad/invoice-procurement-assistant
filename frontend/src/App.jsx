import { useEffect, useState } from "react";
import "./App.css";

const API = "http://localhost:8000";
const KEYS = {
  ap_staff: "ap-staff-demo-key",
  approver: "approver-demo-key",
};

async function readJson(response) {
  const body = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(body.detail || `HTTP ${response.status}`);
  return body;
}

function Badge({ value }) {
  return <span className={`badge ${value}`}>{value}</span>;
}

export default function App() {
  const [role, setRole] = useState("ap_staff");
  const [invoices, setInvoices] = useState([]);
  const [listError, setListError] = useState("");
  const [file, setFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState("");
  const [result, setResult] = useState(null);
  const [checking, setChecking] = useState(false);
  const [check, setCheck] = useState(null);
  const [checkError, setCheckError] = useState("");
  const [approvals, setApprovals] = useState([]);
  const [approvalMessage, setApprovalMessage] = useState("");
  const [comment, setComment] = useState("");
  const [prepared, setPrepared] = useState(null);
  const [question, setQuestion] = useState("");
  const [asking, setAsking] = useState(false);
  const [policyAnswer, setPolicyAnswer] = useState(null);

  const headers = { "X-API-Key": KEYS[role] };

  // Clean display number: position in the list (1, 2, 3...), not the database id.
  function displayNumber(dbId) {
    const position = invoices.findIndex((row) => row.id === dbId);
    return position === -1 ? dbId : position + 1;
  }

  function loadInvoices() {
    fetch(`${API}/invoices`)
      .then(readJson)
      .then(setInvoices)
      .catch((err) => setListError(err.message));
  }

  function loadApprovals() {
    fetch(`${API}/approvals`, { headers })
      .then(readJson)
      .then(setApprovals)
      .catch((err) => setApprovalMessage(err.message));
  }

  useEffect(loadInvoices, []);
  useEffect(loadApprovals, [role]);

  function showInvoice(id) {
    setCheck(null);
    setCheckError("");
    setUploadError("");
    fetch(`${API}/invoices/${id}`)
      .then(readJson)
      .then(setResult)
      .catch((err) => setUploadError(err.message));
  }

  function upload(event) {
    event.preventDefault();
    if (!file) return;
    setUploading(true);
    setUploadError("");
    setResult(null);
    setCheck(null);
    const form = new FormData();
    form.append("file", file);
    fetch(`${API}/extract`, { method: "POST", body: form })
      .then(readJson)
      .then((body) => {
        setResult(body);
        loadInvoices();
      })
      .catch((err) => setUploadError(err.message))
      .finally(() => setUploading(false));
  }

  function runCheck() {
    setChecking(true);
    setCheckError("");
    fetch(`${API}/invoices/${result.id}/check`, { method: "POST" })
      .then(readJson)
      .then(setCheck)
      .catch((err) => setCheckError(err.message))
      .finally(() => setChecking(false));
  }

  function requestApproval() {
    setApprovalMessage("");
    fetch(`${API}/invoices/${result.id}/approval`, { method: "POST", headers })
      .then(readJson)
      .then((body) => {
        setApprovalMessage(`Approval ${body.approval_id} requested.`);
        loadApprovals();
      })
      .catch((err) => setApprovalMessage(`Refused: ${err.message}`));
  }

  function prepareDecision(approvalId, approve) {
    setApprovalMessage("");
    setPrepared(null);
    fetch(`${API}/approvals/${approvalId}/prepare`, {
      method: "POST",
      headers: { ...headers, "Content-Type": "application/json" },
      body: JSON.stringify({ approve, comment }),
    })
      .then(readJson)
      .then(setPrepared)
      .catch((err) => setApprovalMessage(`Refused: ${err.message}`));
  }

  function confirmDecision() {
    fetch(`${API}/approvals/confirm`, {
      method: "POST",
      headers: { ...headers, "Content-Type": "application/json" },
      body: JSON.stringify({ confirmation_token: prepared.confirmation_token }),
    })
      .then(readJson)
      .then((body) => {
        setApprovalMessage(`Decision saved: ${body.status}.`);
        setPrepared(null);
        setComment("");
        loadApprovals();
      })
      .catch((err) => setApprovalMessage(`Refused: ${err.message}`));
  }

  function askPolicy(event) {
    event.preventDefault();
    if (!question.trim()) return;
    setAsking(true);
    setPolicyAnswer(null);
    fetch(`${API}/policy/ask`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    })
      .then(readJson)
      .then(setPolicyAnswer)
      .catch((err) => setPolicyAnswer({ answer: `Failed: ${err.message}`, sections: [] }))
      .finally(() => setAsking(false));
  }

  return (
    <div className="page">
      <div className="header">
        <h1>Invoice and Procurement Assistant</h1>
        <div>
          Acting as:
          <select value={role} onChange={(event) => setRole(event.target.value)}>
            <option value="ap_staff">AP staff</option>
            <option value="approver">Approver</option>
          </select>
        </div>
      </div>
      <h2>Ask the policy</h2>
      <form onSubmit={askPolicy}>
        <input
          placeholder="e.g. Who must approve an invoice of 15,000 USD?"
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
          style={{ width: "60%" }}
        />
        <button type="submit" disabled={!question.trim() || asking}>
          {asking ? "Searching the policies..." : "Ask"}
        </button>
      </form>
      {policyAnswer && (
        <div className="card">
          <p>{policyAnswer.answer}</p>
          {policyAnswer.sections.length > 0 && (
            <p className="muted">
              Sections retrieved: {policyAnswer.sections.join(", ")}
            </p>
          )}
        </div>
      )}
      <h2>Upload an invoice</h2>
      <form onSubmit={upload}>
        <input
          type="file"
          accept="image/*"
          onChange={(event) => setFile(event.target.files[0])}
        />
        <button type="submit" disabled={!file || uploading}>
          {uploading ? "Extracting, this takes 1-3 minutes..." : "Extract"}
        </button>
      </form>
      {uploadError && <p className="error">Failed: {uploadError}</p>}

      {result && (
        <div className="card">
          <h2>
            Invoice {displayNumber(result.id)}{" "}
            <span className="muted">(DB id {result.id})</span>
          </h2>
          <p>
            <b>Seller:</b> {result.invoice.seller_name} <br />
            <b>Client:</b> {result.invoice.client_name} <br />
            <b>Invoice number:</b> {result.invoice.invoice_number} <br />
            <b>Date:</b> {result.invoice.invoice_date}
          </p>
          <table>
            <thead>
              <tr>
                <th>Description</th>
                <th>Quantity</th>
                <th>Total price</th>
              </tr>
            </thead>
            <tbody>
              {result.items.map((item, index) => (
                <tr key={index}>
                  <td>{item.description}</td>
                  <td>{item.quantity}</td>
                  <td>{item.total_price}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p>
            <b>Tax:</b> {result.subtotal.tax} <br />
            <b>Total:</b> {result.subtotal.total}
          </p>
          <p>
            <b>Needs review:</b> {result.needs_review ? "Yes" : "No"}
            {result.flags.length > 0 && <> ({result.flags.join(", ")})</>}
          </p>

          <button onClick={runCheck} disabled={checking}>
            {checking ? "Checking..." : "Run policy check"}
          </button>
          <button onClick={requestApproval}>Request approval</button>
          {checkError && <p className="error">Check failed: {checkError}</p>}
        </div>
      )}

      {check && (
        <div className="card">
          <h2>Policy check</h2>
          <p>
            <b>Decision:</b> <Badge value={check.decision} /> <br />
            <b>Required approver:</b> {check.approver || "none"}
            {check.approval_section && <> ({check.approval_section})</>}
          </p>
          <ul>
            {check.findings.map((finding, index) => (
              <li key={index}>
                [{finding.section}] {finding.verdict}: {finding.reason}
              </li>
            ))}
          </ul>
        </div>
      )}

      <h2>Approvals</h2>
      {approvalMessage && <p className="notice">{approvalMessage}</p>}
      {role === "approver" && (
        <p>
          <input
            placeholder="Comment (required to approve a flagged invoice)"
            value={comment}
            onChange={(event) => setComment(event.target.value)}
            style={{ width: "60%" }}
          />
        </p>
      )}
      {prepared && (
        <div className="card">
          <p>
            <b>Preview:</b> {prepared.preview}
          </p>
          <button onClick={confirmDecision}>Confirm</button>
          <button className="secondary" onClick={() => setPrepared(null)}>
            Cancel
          </button>
        </div>
      )}
      <table>
        <thead>
          <tr>
            <th>#</th>
            <th>Invoice</th>
            <th>Policy</th>
            <th>Needs</th>
            <th>Status</th>
            <th>Comment</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          {approvals.map((row, index) => (
            <tr key={row.id}>
              <td>{index + 1}</td>
              <td>{displayNumber(row.invoice_id)}</td>
              <td>
                <Badge value={row.policy_decision} />
              </td>
              <td>{row.required_approver}</td>
              <td>
                <Badge value={row.status} />
              </td>
              <td>{row.comment}</td>
              <td>
                {role === "approver" && row.status === "pending" && (
                  <>
                    <button onClick={() => prepareDecision(row.id, true)}>
                      Approve
                    </button>
                    <button
                      className="danger"
                      onClick={() => prepareDecision(row.id, false)}
                    >
                      Reject
                    </button>
                  </>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      <h2>Stored invoices</h2>
      {listError && <p className="error">Could not load invoices: {listError}</p>}
      <table>
        <thead>
          <tr>
            <th>#</th>
            <th>File</th>
            <th>Seller</th>
            <th>Total</th>
            <th>Needs review</th>
            <th>DB id</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          {invoices.map((row, index) => (
            <tr key={row.id}>
              <td>{index + 1}</td>
              <td>{row.file_name}</td>
              <td>{row.seller_name}</td>
              <td>{row.total}</td>
              <td>{row.needs_review ? "Yes" : "No"}</td>
              <td className="muted">{row.id}</td>
              <td>
                <button onClick={() => showInvoice(row.id)}>Open</button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}