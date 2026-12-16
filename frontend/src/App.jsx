import { useState, useEffect } from "react"
const API = import.meta.env.VITE_API_URL || "http://localhost:5000"
const headers = { "X-API-Key": import.meta.env.VITE_API_KEY }

function App() {
  const [reviews, setReviews] = useState([])
  const [selectedReview, setSelectedReview] = useState(null)
  const [reviewDetails, setReviewDetails] = useState(null)

  useEffect(() => {
    fetch(`${API}/api/reviews`, { headers })
      .then(res => res.json())
      .then(data => setReviews(data))
  }, [])

  useEffect(() => {
    if (!selectedReview) {
      setReviewDetails(null)
      return
    }
    fetch(`${API}/api/reviews/${selectedReview.id}`, { headers })
      .then(res => res.json())
      .then(data => setReviewDetails(data))
  }, [selectedReview])

  if (selectedReview) {
    return (
      <div>
        <button className="back-btn" onClick={() => setSelectedReview(null)}>
          ← Back
        </button>
        <h1>PR #{selectedReview.pr_number} · {selectedReview.repo_full_name}</h1>
        <p className="card-meta" style={{ marginBottom: "1.5rem" }}>
          <span className={`status ${selectedReview.status}`}>
            {selectedReview.status}
          </span>
          <span>{selectedReview.comment_count} comments</span>
        </p>

        <h2>Review Comments</h2>
        {reviewDetails && reviewDetails.comments.map(comment => (
          <div key={comment.id} className={`comment-card ${comment.severity}`}>
            <p className="comment-location">
              {comment.file_path} · line {comment.line_number}
            </p>
            <p className={`comment-severity ${comment.severity}`}>
              {comment.severity}
            </p>
            <p className="comment-text">{comment.comment_text}</p>
          </div>
        ))}
      </div>
    )
  }

  return (
    <div>
      <h1>AI Code Review Dashboard</h1>
      {reviews.map(review => (
        <div key={review.id} className="card">
          <div className="card-header">
            <div>
              <p className="repo-name">{review.repo_full_name}</p>
              <p className="pr-number">PR #{review.pr_number}</p>
            </div>
            <button onClick={() => setSelectedReview(review)}>
              View Details
            </button>
          </div>
          <div className="card-meta">
            <span className={`status ${review.status}`}>{review.status}</span>
            <span>{review.comment_count} comments</span>
            <span>{review.completed_at
              ? new Date(review.completed_at).toLocaleDateString()
              : "in progress"}
            </span>
          </div>
        </div>
      ))}
    </div>
  )
}

export default App