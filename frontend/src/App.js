import { useState, useEffect } from "react";
import "@/App.css";
import axios from "axios";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { FileText, Upload, Clock, FileIcon, Loader2 } from "lucide-react";
import { Button } from "./components/ui/button";
import { Card } from "./components/ui/card";
import { ScrollArea } from "./components/ui/scroll-area";
import { toast } from "sonner";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function App() {
  const [documents, setDocuments] = useState([]);
  const [selectedDoc, setSelectedDoc] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [dragActive, setDragActive] = useState(false);

  useEffect(() => {
    fetchDocuments();
  }, []);

  const fetchDocuments = async () => {
    try {
      const response = await axios.get(`${API}/documents`);
      setDocuments(response.data);
    } catch (error) {
      console.error("Error fetching documents:", error);
      toast.error("Error al cargar documentos");
    }
  };

  const handleFileUpload = async (file) => {
    if (!file) return;

    if (!file.name.endsWith(".pdf")) {
      toast.error("Solo se permiten archivos PDF");
      return;
    }

    setUploading(true);
    const formData = new FormData();
    formData.append("file", file);

    try {
      const response = await axios.post(`${API}/parse-pdf`, formData, {
        headers: {
          "Content-Type": "multipart/form-data",
        },
      });

      toast.success("PDF procesado exitosamente");
      setSelectedDoc(response.data);
      await fetchDocuments();
    } catch (error) {
      console.error("Error uploading file:", error);
      toast.error(error.response?.data?.detail || "Error al procesar el PDF");
    } finally {
      setUploading(false);
    }
  };

  const handleDrag = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === "dragenter" || e.type === "dragover") {
      setDragActive(true);
    } else if (e.type === "dragleave") {
      setDragActive(false);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);

    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFileUpload(e.dataTransfer.files[0]);
    }
  };

  const formatDate = (dateString) => {
    const date = new Date(dateString);
    return date.toLocaleString("es-ES", {
      year: "numeric",
      month: "short",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  };

  const formatFileSize = (bytes) => {
    if (bytes < 1024) return bytes + " B";
    if (bytes < 1048576) return (bytes / 1024).toFixed(1) + " KB";
    return (bytes / 1048576).toFixed(1) + " MB";
  };

  return (
    <div className="app-container">
      <div className="sidebar">
        <div className="sidebar-header">
          <FileText className="header-icon" />
          <h1>Analizador de Partes</h1>
        </div>

        <div className="upload-section">
          <div
            className={`upload-area ${dragActive ? "drag-active" : ""} ${
              uploading ? "uploading" : ""
            }`}
            onDragEnter={handleDrag}
            onDragLeave={handleDrag}
            onDragOver={handleDrag}
            onDrop={handleDrop}
            data-testid="upload-area"
          >
            <input
              type="file"
              id="file-upload"
              accept=".pdf"
              onChange={(e) =>
                e.target.files && handleFileUpload(e.target.files[0])
              }
              style={{ display: "none" }}
              disabled={uploading}
              data-testid="file-input"
            />
            <label htmlFor="file-upload" className="upload-label">
              {uploading ? (
                <>
                  <Loader2 className="upload-icon spinning" />
                  <span>Procesando...</span>
                </>
              ) : (
                <>
                  <Upload className="upload-icon" />
                  <span className="upload-text">Subir PDF</span>
                  <span className="upload-hint">
                    Arrastra aquí o haz clic para seleccionar
                  </span>
                </>
              )}
            </label>
          </div>
        </div>

        <div className="history-section">
          <h2 className="history-title">
            <Clock className="section-icon" />
            Historial
          </h2>
          <ScrollArea className="history-list">
            {documents.length === 0 ? (
              <div className="empty-state">
                <FileIcon className="empty-icon" />
                <p>No hay documentos procesados</p>
              </div>
            ) : (
              documents.map((doc) => (
                <Card
                  key={doc.id}
                  className={`history-item ${
                    selectedDoc?.id === doc.id ? "active" : ""
                  }`}
                  onClick={() => setSelectedDoc(doc)}
                  data-testid={`history-item-${doc.id}`}
                >
                  <div className="item-content">
                    <FileText className="item-icon" />
                    <div className="item-info">
                      <p className="item-filename">{doc.filename}</p>
                      <p className="item-meta">
                        {formatDate(doc.timestamp)} • {formatFileSize(doc.file_size)}
                      </p>
                    </div>
                  </div>
                </Card>
              ))
            )}
          </ScrollArea>
        </div>
      </div>

      <div className="main-content">
        {selectedDoc ? (
          <>
            <div className="content-header">
              <div>
                <h2 className="doc-title" data-testid="doc-title">{selectedDoc.filename}</h2>
                <p className="doc-meta">
                  Procesado el {formatDate(selectedDoc.timestamp)}
                </p>
              </div>
            </div>
            <ScrollArea className="markdown-container">
              <div className="markdown-content" data-testid="markdown-content">
                <ReactMarkdown remarkPlugins={[remarkGfm]}>
                  {selectedDoc.parsed_content}
                </ReactMarkdown>
              </div>
            </ScrollArea>
          </>
        ) : (
          <div className="empty-content">
            <FileText className="empty-content-icon" />
            <h3>Bienvenido al Analizador de Partes</h3>
            <p>
              Sube un archivo PDF para extraer y visualizar su información
              estructurada
            </p>
          </div>
        )}
      </div>
    </div>
  );
}

export default App;