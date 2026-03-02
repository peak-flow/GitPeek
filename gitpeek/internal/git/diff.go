package git

import (
	"regexp"
	"strconv"
	"strings"
)

var hunkHeaderRe = regexp.MustCompile(`@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@`)

// ParseDiff parses unified diff text into a DiffResult.
func ParseDiff(diffText string, base, head, mode string) *DiffResult {
	result := &DiffResult{
		Base:  base,
		Head:  head,
		Mode:  mode,
		Files: []FileDiff{},
	}

	if strings.TrimSpace(diffText) == "" {
		return result
	}

	var currentFile *FileDiff
	var currentHunk *Hunk
	oldLineNo, newLineNo := 0, 0

	lines := strings.Split(diffText, "\n")
	for i := 0; i < len(lines); i++ {
		line := lines[i]

		if strings.HasPrefix(line, "diff --git") {
			if currentFile != nil {
				result.Files = append(result.Files, *currentFile)
			}
			re := regexp.MustCompile(`diff --git a/(.*) b/(.*)`)
			m := re.FindStringSubmatch(line)
			if m != nil {
				currentFile = &FileDiff{Path: m[2], OldPath: m[1], Status: "modified", Hunks: []Hunk{}}
			} else {
				currentFile = &FileDiff{Path: "unknown", Status: "modified", Hunks: []Hunk{}}
			}
			currentHunk = nil
			continue
		}

		if currentFile == nil {
			continue
		}

		if strings.HasPrefix(line, "new file") {
			currentFile.Status = "added"
			continue
		}
		if strings.HasPrefix(line, "deleted file") {
			currentFile.Status = "deleted"
			continue
		}
		if strings.HasPrefix(line, "rename from") {
			currentFile.Status = "renamed"
			continue
		}
		if strings.HasPrefix(line, "rename to") {
			continue
		}
		if strings.HasPrefix(line, "Binary files") {
			currentFile.IsBinary = true
			continue
		}
		if strings.HasPrefix(line, "index ") || strings.HasPrefix(line, "---") || strings.HasPrefix(line, "+++") {
			continue
		}

		if strings.HasPrefix(line, "@@") {
			m := hunkHeaderRe.FindStringSubmatch(line)
			oldStart, oldCount, newStart, newCount := 1, 0, 1, 0
			if m != nil {
				oldStart, _ = strconv.Atoi(m[1])
				if m[2] != "" {
					oldCount, _ = strconv.Atoi(m[2])
				} else {
					oldCount = 1
				}
				newStart, _ = strconv.Atoi(m[3])
				if m[4] != "" {
					newCount, _ = strconv.Atoi(m[4])
				} else {
					newCount = 1
				}
			}
			currentHunk = &Hunk{
				Header:   line,
				OldStart: oldStart, OldCount: oldCount,
				NewStart: newStart, NewCount: newCount,
				Lines: []DiffLine{},
			}
			currentFile.Hunks = append(currentFile.Hunks, *currentHunk)
			oldLineNo = oldStart
			newLineNo = newStart
			continue
		}

		if len(currentFile.Hunks) == 0 {
			continue
		}
		hunkIdx := len(currentFile.Hunks) - 1

		if strings.HasPrefix(line, "+") && !strings.HasPrefix(line, "+++") {
			n := newLineNo
			currentFile.Hunks[hunkIdx].Lines = append(currentFile.Hunks[hunkIdx].Lines, DiffLine{
				Type: "added", Content: line[1:], NewNo: &n,
			})
			newLineNo++
			currentFile.Additions++
		} else if strings.HasPrefix(line, "-") && !strings.HasPrefix(line, "---") {
			o := oldLineNo
			currentFile.Hunks[hunkIdx].Lines = append(currentFile.Hunks[hunkIdx].Lines, DiffLine{
				Type: "removed", Content: line[1:], OldNo: &o,
			})
			oldLineNo++
			currentFile.Deletions++
		} else if strings.HasPrefix(line, " ") || line == "" {
			content := ""
			if strings.HasPrefix(line, " ") {
				content = line[1:]
			}
			o, n := oldLineNo, newLineNo
			currentFile.Hunks[hunkIdx].Lines = append(currentFile.Hunks[hunkIdx].Lines, DiffLine{
				Type: "context", Content: content, OldNo: &o, NewNo: &n,
			})
			oldLineNo++
			newLineNo++
		}
	}

	if currentFile != nil {
		result.Files = append(result.Files, *currentFile)
	}

	for _, f := range result.Files {
		result.TotalAdditions += f.Additions
		result.TotalDeletions += f.Deletions
	}

	return result
}

// GetDiff runs git diff with the appropriate flags for the given mode.
func GetDiff(dir, mode, ref string) (*DiffResult, error) {
	var args []string
	var base, head string

	switch mode {
	case "staged":
		args = []string{"diff", "--no-color", "--cached"}
		base = "HEAD"
		head = "staged"
	case "uncommitted":
		args = []string{"diff", "--no-color"}
		base = "HEAD"
		head = "working tree"
	case "branch":
		if ref == "" {
			defaultBranch, err := GetDefaultBranch(dir)
			if err != nil {
				return nil, err
			}
			ref = defaultBranch
		}
		mergeBase, err := runGit(dir, "merge-base", ref, "HEAD")
		if err != nil {
			mergeBase = ref
		}
		args = []string{"diff", "--no-color", mergeBase, "HEAD"}
		base = ref
		currentBranch, _ := GetCurrentBranch(dir)
		head = currentBranch
	case "commit":
		if ref == "" {
			ref = "HEAD~1"
		}
		args = []string{"diff", "--no-color", ref, "HEAD"}
		base = ref
		head = "HEAD"
	default:
		args = []string{"diff", "--no-color"}
		base = "HEAD"
		head = "working tree"
	}

	out, err := runGit(dir, args...)
	if err != nil {
		return nil, err
	}

	return ParseDiff(out, base, head, mode), nil
}
